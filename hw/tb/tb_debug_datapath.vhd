-- tb_debug_datapath.vhd -- FAST single-vector datapath probe
-- Research flag, never a diagnosis, not a medical device.
-- Feeds ONE vector, prints s2 / t / kq / acc for the first 4 support vectors.
-- Runs in a few thousand cycles (seconds), not the full 25-vector suite.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;
use ieee.std_logic_textio.all;

entity tb_debug_datapath is
  generic (
    N_LANES_G : integer := 8;
    VEC_FILE  : string  := "vectors/tb_input.txt"
  );
end entity;

architecture sim of tb_debug_datapath is
  constant CLK_HALF : time := 5 ns;
  signal clk, rst : std_logic := '0';
  signal in_valid, in_ready, in_last : std_logic := '0';
  signal in_data : signed(23 downto 0) := (others => '0');
  signal out_valid, out_decision, busy, error_partial : std_logic;
  signal out_decision_value : signed(47 downto 0);
  signal dbg_state, err_count : integer;
  signal dbg_s2 : signed(39 downto 0);
  signal dbg_t  : signed(16 downto 0);
  signal dbg_kq : unsigned(16 downto 0);
  signal dbg_scaled0 : signed(15 downto 0);
  signal dbg_acc : signed(47 downto 0);
  signal dbg_scaled_min, dbg_scaled_max : signed(15 downto 0);
  signal dbg_lane0, dbg_laneN : signed(39 downto 0);
  signal dbg_max_idx, dbg_sat_cnt : integer;
  signal dbg_max_raw, dbg_max_mean, dbg_max_inv : signed(23 downto 0);
  signal dbg_scale_idx, dbg_sc_cnt : integer;
  signal dbg_scaler_out : signed(15 downto 0);
  signal dbg_sc_raw, dbg_sc_mean, dbg_sc_inv : signed(23 downto 0);
  signal cyc : integer := 0;
  signal done : boolean := false;
begin
  clk <= not clk after CLK_HALF;

  dut : entity work.svc_rbf_infer
    generic map (N_LANES => N_LANES_G)
    port map (
      clk => clk, rst => rst, in_valid => in_valid, in_ready => in_ready,
      in_data => in_data, in_last => in_last, out_valid => out_valid,
      out_decision_value => out_decision_value, out_decision => out_decision,
      busy => busy, error_partial => error_partial, dbg_state => dbg_state,
      err_count => err_count,
      dbg_s2 => dbg_s2, dbg_t => dbg_t, dbg_kq => dbg_kq,
      dbg_scaled0 => dbg_scaled0, dbg_acc => dbg_acc,
      dbg_scaled_min => dbg_scaled_min, dbg_scaled_max => dbg_scaled_max,
      dbg_lane0 => dbg_lane0, dbg_laneN => dbg_laneN,
      dbg_max_idx => dbg_max_idx, dbg_max_raw => dbg_max_raw,
      dbg_max_mean => dbg_max_mean, dbg_max_inv => dbg_max_inv,
      dbg_sat_cnt => dbg_sat_cnt,
      dbg_scale_idx => dbg_scale_idx, dbg_scaler_out => dbg_scaler_out,
      dbg_sc_cnt => dbg_sc_cnt,
      dbg_sc_raw => dbg_sc_raw, dbg_sc_mean => dbg_sc_mean, dbg_sc_inv => dbg_sc_inv
    );

  process(clk) begin
    if rising_edge(clk) then cyc <= cyc + 1; end if;
  end process;

  -- report on every FSM-state change (delta after the edge) ----------------
  probe: process
    variable exp_n  : integer := 0;
    variable sc_n   : integer := 0;
    variable scale_n : integer := 0;
  begin
    wait until dbg_state'event;
    wait for 1 ns;                 -- let all delta cycles settle
    if dbg_state = 2 and scale_n < 6 then
      report "SCALE n=" & integer'image(scale_n) &
             " idx=" & integer'image(dbg_scale_idx) &
             " out=" & integer'image(to_integer(dbg_scaler_out)) &
             " wptr=" & integer'image(dbg_sc_cnt)
        severity note;
      scale_n := scale_n + 1;
    end if;
    if dbg_state = 3 and sc_n = 0 then
      report "SCALED min=" & integer'image(to_integer(dbg_scaled_min)) &
             " max=" & integer'image(to_integer(dbg_scaled_max)) &
             " s0=" & integer'image(to_integer(dbg_scaled0)) &
             " sat_cnt=" & integer'image(dbg_sat_cnt)
        severity note;
      report "MAXFEAT idx=" & integer'image(dbg_max_idx) &
             " raw=" & integer'image(to_integer(dbg_max_raw)) &
             " mean=" & integer'image(to_integer(dbg_max_mean)) &
             " inv=" & integer'image(to_integer(dbg_max_inv))
        severity note;
      sc_n := 1;
    end if;
    if dbg_state = 6 then
      report "FINISH coef_acc=" & integer'image(to_integer(dbg_acc)) &
             " decision=" & integer'image(to_integer(out_decision_value))
        severity note;
    end if;
    if dbg_state = 4 then
      report "K" & integer'image(exp_n) & "=" & integer'image(to_integer(dbg_kq)) &
             " t=" & integer'image(to_integer(dbg_t))
        severity note;
    end if;
    if dbg_state = 5 then
      report "A" & integer'image(exp_n) & "=" & integer'image(to_integer(dbg_acc))
        severity note;
      exp_n := exp_n + 1;
    end if;
  end process;

  -- clock-by-clock trace during SCALE (first 8 cycles)
  scale_trace: process
    variable n : integer := 0;
  begin
    loop
      wait until rising_edge(clk);
      wait for 1 ns;
      if dbg_state = 2 and n < 8 then
        report "SCYCLE n=" & integer'image(n) &
               " idx=" & integer'image(dbg_scale_idx) &
               " raw=" & integer'image(to_integer(dbg_sc_raw)) &
               " mean=" & integer'image(to_integer(dbg_sc_mean)) &
               " inv=" & integer'image(to_integer(dbg_sc_inv)) &
               " out=" & integer'image(to_integer(dbg_scaler_out)) &
               " wptr=" & integer'image(dbg_sc_cnt)
          severity note;
        n := n + 1;
      end if;
    end loop;
  end process;

  -- stimulus: one vector ----------------------------------------------------
  stim: process
    file f : text open read_mode is VEC_FILE;
    variable l : line;
    variable exp_val, exp_bit, rv : integer;
  begin
    rst <= '1'; in_valid <= '0'; in_last <= '0';
    wait until rising_edge(clk); wait until rising_edge(clk);
    rst <= '0';
    wait until rising_edge(clk);

    readline(f, l);
    read(l, exp_val); read(l, exp_bit);
    report "PROBE expected=" & integer'image(exp_val) & "/" & integer'image(exp_bit)
      severity note;

    for j in 0 to 59 loop
      wait until (in_ready = '1' and rising_edge(clk));
      wait for 1 ns;
      read(l, rv);
      in_data <= to_signed(rv, 24);
      in_valid <= '1';
      if j = 59 then in_last <= '1'; else in_last <= '0'; end if;
      wait until (in_valid = '1' and in_ready = '1' and rising_edge(clk));
      in_valid <= '0'; in_last <= '0';
    end loop;

    wait until out_valid = '1' for 200 us;
    report "PROBE RESULT got=" & integer'image(to_integer(out_decision_value)) &
           "/" & std_logic'image(out_decision) &
           " err_count=" & integer'image(err_count) &
           " cycles=" & integer'image(cyc)
      severity note;
    file_close(f);
    done <= true;
    wait;
  end process;

  watchdog: process
  begin
    wait for 500 us;
    if not done then
      report "PROBE WATCHDOG expired; state=" & integer'image(dbg_state) &
             " cyc=" & integer'image(cyc) severity failure;
    end if;
    wait;
  end process;
end architecture;
