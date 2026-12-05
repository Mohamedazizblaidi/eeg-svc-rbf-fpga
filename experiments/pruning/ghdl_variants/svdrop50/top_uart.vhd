-- top_uart.vhd -- Stage 2, OPTIONAL board wrapper (separate from the core)
-- Research flag, never a diagnosis, not a medical device.
--
-- UART framing (115200 8N1 default):
--   HOST -> FPGA: 0xA5 start, then 60 x 3 bytes of signed Q10.14 (big-endian,
--                 MSB first), then 1 checksum byte = XOR of the 181 preceding bytes.
--   FPGA -> HOST: status (0x00 = OK, 0xFF = frame/checksum error),
--                 6 bytes decision value (48-bit signed, MSB first),
--                 1 byte decision bit, 4 bytes free-running cycle counter (MSB first),
--                 1 checksum byte = XOR of the 12 preceding bytes.
-- The 60-value vector is one subject-level inference unit.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity top_uart is
  generic (
    CLK_HZ : integer := 100_000_000;
    BAUD   : integer := 115200
  );
  port (
    clk        : in  std_logic;
    rst        : in  std_logic;
    uart_rx    : in  std_logic;
    uart_tx    : out std_logic;
    led_decision: out std_logic;
    led_busy   : out std_logic
  );
end entity;

architecture rtl of top_uart is
  constant BAUD_DIV : integer := CLK_HZ / (BAUD*16);
  signal tick16   : std_logic := '0';
  signal cnt16    : integer range 0 to BAUD_DIV-1 := 0;

  -- RX
  type rx_state_t is (RX_IDLE, RX_START, RX_DATA, RX_STOP);
  signal rx_state : rx_state_t := RX_IDLE;
  signal rx_bit   : integer range 0 to 7 := 0;
  signal rx_sh    : std_logic_vector(7 downto 0) := (others => '0');
  signal rx_byte  : std_logic_vector(7 downto 0) := (others => '0');
  signal rx_valid : std_logic := '0';
  signal rx_count : integer range 0 to BAUD_DIV/2-1 := 0;

  -- frame buffer
  type byte_array_t is array (0 to 180) of std_logic_vector(7 downto 0);
  signal rx_buf   : byte_array_t;
  signal byte_idx : integer range 0 to 181 := 0;
  signal chk_calc : std_logic_vector(7 downto 0) := (others => '0');
  signal frame_ok : std_logic := '0';

  -- inference core
  type feat_array_t is array (0 to 59) of signed(23 downto 0);
  signal feats    : feat_array_t;
  signal core_start : std_logic := '0';
  signal core_valid : std_logic;
  signal core_ready : std_logic;
  signal core_last  : std_logic;
  signal core_data  : signed(23 downto 0);
  signal core_dec   : signed(47 downto 0);
  signal core_bit   : std_logic;
  signal core_busy  : std_logic;
  signal busy_d     : std_logic := '0';
  signal send_idx   : integer range 0 to 60 := 0;
  signal cycle_cnt  : unsigned(31 downto 0) := (others => '0');

  -- TX
  type tx_state_t is (TX_IDLE, TX_START, TX_DATA, TX_STOP);
  signal tx_state : tx_state_t := TX_IDLE;
  signal tx_bit   : integer range 0 to 7 := 0;
  signal tx_sh    : std_logic_vector(7 downto 0) := (others => '0');
  signal tx_byte  : std_logic_vector(7 downto 0) := (others => '0');
  signal tx_req : std_logic := '0';
  signal tx_busy  : std_logic := '0';
  type resp_array_t is array (0 to 12) of std_logic_vector(7 downto 0);
  signal tx_out   : resp_array_t; -- 13 response bytes
  signal tx_idx   : integer range 0 to 12 := 0;
  signal status_b : std_logic_vector(7 downto 0) := (others => '0');
  signal resp_chk : std_logic_vector(7 downto 0) := (others => '0');
begin
  -- 16x baud tick --------------------------------------------------------
  process(clk)
  begin
    if rising_edge(clk) then
      tick16 <= '0';
      if cnt16 = BAUD_DIV-1 then cnt16 <= 0; tick16 <= '1';
      else cnt16 <= cnt16 + 1; end if;
      cycle_cnt <= cycle_cnt + 1;
    end if;
  end process;

  -- UART RX (16x oversample, sample at 8) ---------------------------------
  process(clk)
  begin
    if rising_edge(clk) then
      if rst = '1' then
        rx_state <= RX_IDLE; rx_valid <= '0'; rx_bit <= 0; rx_count <= 0;
      elsif tick16 = '1' then
        rx_valid <= '0';
        case rx_state is
          when RX_IDLE =>
            if uart_rx = '0' then rx_state <= RX_START; rx_count <= 0; end if;
          when RX_START =>
            if rx_count = 8 then
              if uart_rx = '0' then rx_state <= RX_DATA; rx_bit <= 0; rx_sh <= (others => '0');
              else rx_state <= RX_IDLE; end if;
              rx_count <= 0;
            else rx_count <= rx_count + 1; end if;
          when RX_DATA =>
            if rx_count = 15 then
              rx_sh(rx_bit) <= uart_rx;
              if rx_bit = 7 then rx_state <= RX_STOP; rx_bit <= 0;
              else rx_bit <= rx_bit + 1; end if;
              rx_count <= 0;
            else rx_count <= rx_count + 1; end if;
          when RX_STOP =>
            if rx_count = 8 then
              rx_byte <= rx_sh; rx_valid <= '1'; rx_state <= RX_IDLE;
            else rx_count <= rx_count + 1; end if;
        end case;
      end if;
    end if;
  end process;

  -- frame decode ----------------------------------------------------------
  process(clk)
    variable b : std_logic_vector(7 downto 0);
    variable tmp3 : std_logic_vector(23 downto 0);
  begin
    if rising_edge(clk) then
      if rst = '1' then
        byte_idx <= 0; chk_calc <= (others => '0'); frame_ok <= '0'; core_start <= '0';
      elsif rx_valid = '1' then
        b := rx_byte;
        if byte_idx = 0 then
          if b = x"A5" then byte_idx <= 1; chk_calc <= x"A5";
          else byte_idx <= 0; end if;
        elsif byte_idx < 181 then
          rx_buf(byte_idx-1) <= b;
          chk_calc <= chk_calc xor b;
          byte_idx <= byte_idx + 1;
        else
          if b = chk_calc then frame_ok <= '1';
          else frame_ok <= '0'; end if;
          byte_idx <= 0;
        end if;
      end if;
      if frame_ok = '1' then
        status_b <= x"00";
        for j in 0 to 59 loop
          tmp3 := rx_buf(3*j) & rx_buf(3*j+1) & rx_buf(3*j+2);
          feats(j) <= signed(tmp3);
        end loop;
        core_start <= '1'; frame_ok <= '0'; send_idx <= 0;
      end if;
      if core_start = '1' then core_start <= '0'; end if;
    end if;
  end process;

  -- feed core one feature per cycle --------------------------------------
  process(clk)
  begin
    if rising_edge(clk) then
      if core_start = '1' then send_idx <= 0; end if;
      if core_ready = '1' and core_valid = '1' and send_idx < 60 then
        send_idx <= send_idx + 1;
      end if;
    end if;
  end process;
  core_valid <= '1' when (send_idx < 60 and core_start = '0') else '0';
  core_data  <= feats(send_idx) when send_idx < 60 else (others => '0');
  core_last  <= '1' when send_idx = 59 else '0';

  core : entity work.svc_rbf_infer
    port map (clk => clk, rst => rst, in_valid => core_valid, in_ready => core_ready,
      in_data => core_data, in_last => core_last, out_valid => open,
      out_decision_value => core_dec, out_decision => core_bit, busy => core_busy,
      error_partial => open, dbg_state => open, err_count => open);

  -- response assembly (status + 6 value bytes + bit + 4 cycle bytes + chk)
  process(clk)
    variable b : std_logic_vector(7 downto 0);
    variable v1,v2,v3,v4,v5,v6,vbit : std_logic_vector(7 downto 0);
    variable c1,c2,c3,c4 : std_logic_vector(7 downto 0);
  begin
    if rising_edge(clk) then
      if rst = '1' then tx_req <= '0'; tx_idx <= 0;
      elsif busy_d = '1' and core_busy = '0' and tx_idx = 0 then
        -- response is transmitted after inference; one-byte scheduler
        v1 := std_logic_vector(core_dec(47 downto 40));
        v2 := std_logic_vector(core_dec(39 downto 32));
        v3 := std_logic_vector(core_dec(31 downto 24));
        v4 := std_logic_vector(core_dec(23 downto 16));
        v5 := std_logic_vector(core_dec(15 downto 8));
        v6 := std_logic_vector(core_dec(7 downto 0));
        vbit := "0000000" & core_bit;
        c1 := std_logic_vector(cycle_cnt(31 downto 24));
        c2 := std_logic_vector(cycle_cnt(23 downto 16));
        c3 := std_logic_vector(cycle_cnt(15 downto 8));
        c4 := std_logic_vector(cycle_cnt(7 downto 0));
        tx_out(0)  <= status_b;  tx_out(1)  <= v1; tx_out(2)  <= v2;
        tx_out(3)  <= v3;        tx_out(4)  <= v4; tx_out(5)  <= v5;
        tx_out(6)  <= v6;        tx_out(7)  <= vbit;
        tx_out(8)  <= c1;        tx_out(9)  <= c2; tx_out(10) <= c3; tx_out(11) <= c4;
        resp_chk <= status_b xor v1 xor v2 xor v3 xor v4 xor v5 xor v6 xor vbit
                             xor c1 xor c2 xor c3 xor c4;
        tx_idx <= 1;
      elsif tx_idx > 0 and tx_busy = '0' then
        if tx_idx <= 12 then
          tx_byte <= tx_out(tx_idx-1); tx_req <= '1'; tx_idx <= tx_idx + 1;
        else
          tx_byte <= resp_chk; tx_req <= '1'; tx_idx <= 0;
        end if;
      end if;
      if tx_req = '1' then tx_req <= '0'; end if;
      busy_d <= core_busy;
    end if;
  end process;

  -- UART TX (16x oversample) ---------------------------------------------
  process(clk)
  begin
    if rising_edge(clk) then
      if rst = '1' then
        tx_state <= TX_IDLE; uart_tx <= '1'; tx_busy <= '0'; tx_bit <= 0;
      elsif tick16 = '1' then
        case tx_state is
          when TX_IDLE =>
            uart_tx <= '1'; tx_busy <= '0';
            if tx_req = '1' then tx_state <= TX_START; tx_sh <= tx_byte; tx_bit <= 0; end if;
          when TX_START =>
            uart_tx <= '0'; tx_busy <= '1'; tx_state <= TX_DATA;
          when TX_DATA =>
            uart_tx <= tx_sh(tx_bit);
            if tx_bit = 7 then tx_state <= TX_STOP;
            else tx_bit <= tx_bit + 1; end if;
          when TX_STOP =>
            uart_tx <= '1'; tx_state <= TX_IDLE; tx_busy <= '0';
        end case;
      end if;
    end if;
  end process;

  led_decision <= core_bit;
  led_busy <= core_busy;
end architecture;
