-- tb_smoke.vhd -- Stage 3 fix. NO file reading. Single hard-coded vector.
-- Watchdog derived from the REAL generics, never a hard-coded ns constant.
-- Research flag, never a diagnosis, not a medical device.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;
use work.smoke_consts_pkg.all;  -- Deterministic synthetic all-zero input

entity tb_smoke is
  generic (
    N_LANES    : integer := 8;
    N_FEATURES : integer := 60;
    N_SV       : integer := 60;
    CLK_NS     : real    := 10.0
  );
end entity;
architecture sim of tb_smoke is
  -- cycle budget from STAGE_2.md: IDLE1 + LOAD(F) + SCALE(F+1) + N_SV*(G+2) + FINISH1
  constant G        : integer := (N_FEATURES + N_LANES - 1) / N_LANES;
  constant CYC_BUDGET : integer := 1 + N_FEATURES + (N_FEATURES+1) + N_SV*(G+2) + 1;
  constant WATCH_NS_INT : integer := integer(3.0 * real(CYC_BUDGET) * CLK_NS);
  constant WATCH_NS : time := WATCH_NS_INT * 1 ns;
  constant CLK_HALF : time := integer(CLK_NS / 2.0) * 1 ns;

  signal clk, rst : std_logic := '0';
  signal iv, ir, il, ov, ob, ep : std_logic := '0';
  signal id : signed(23 downto 0) := (others => '0');
  signal od : signed(47 downto 0);
  signal state : integer range 0 to 6;
  signal err_cnt : integer;
  signal cyc : integer := 0;
  signal done : boolean := false;
begin
  clk <= not clk after CLK_HALF;
  dut: entity work.svc_rbf_infer
    generic map (N_LANES => N_LANES)
    port map (clk=>clk, rst=>rst, in_valid=>iv, in_ready=>ir, in_data=>id,
              in_last=>il, out_valid=>ov, out_decision_value=>od,
              out_decision=>ob, busy=>open, error_partial=>ep,
              dbg_state=>state, err_count=>err_cnt);

  cyc_proc: process(clk) begin
    if rising_edge(clk) then cyc <= cyc + 1; end if;
  end process;

  mon: process
    variable prev : integer := -1;
  begin
    wait until rising_edge(clk);
    if state /= prev then
      report "STATE=" & integer'image(state) & " cyc=" & integer'image(cyc) &
             " iv=" & std_logic'image(iv) & " ir=" & std_logic'image(ir) &
             " il=" & std_logic'image(il) & " ep=" & std_logic'image(ep) &
             " ov=" & std_logic'image(ov) severity note;
      prev := state;
    end if;
  end process;

  stim: process
    file f_out : text open write_mode is "build/sim_out.txt";
    variable l : line;
    variable bit_i : integer := 0;
  begin
    report "SMOKE BUDGET: N_LANES=" & integer'image(N_LANES) &
           " G=" & integer'image(G) &
           " cycles/vector=" & integer'image(CYC_BUDGET) &
           " watchdog=" & time'image(WATCH_NS) severity note;
    report "SMOKE START: n_features=" & integer'image(SMOKE_VEC'length) &
           " expected_dec=" & integer'image(SMOKE_EXP_DEC) severity note;
    rst <= '1'; iv <= '0'; il <= '0';
    for k in 1 to 5 loop wait until rising_edge(clk); end loop;
    rst <= '0';
    wait until rising_edge(clk);
    assert not (ov = 'U' or ov = 'X' or ir = 'U' or ir = 'X' or ep = 'U' or ep = 'X')
      report "output/control signal is U or X after reset" severity failure;

    -- handshake-driven driver: advance ONLY when in_valid AND in_ready are both '1'
    -- at a rising edge. Never advance on a fixed schedule.
    for j in 0 to N_FEATURES-1 loop
      wait until (ir = '1' and rising_edge(clk));   -- wait for ready at the edge
      wait for 1 ns;                                 -- drive shortly after the edge
      id <= to_signed(SMOKE_VEC(j), 24);
      iv <= '1';
      if j = N_FEATURES-1 then il <= '1'; else il <= '0'; end if;
      wait until (iv = '1' and ir = '1' and rising_edge(clk));  -- acceptance edge
      iv <= '0'; il <= '0';
    end loop;
    report "FED " & integer'image(N_FEATURES) & " features; state=" &
           integer'image(state) & " ep=" & std_logic'image(ep) &
           " err_cnt=" & integer'image(err_cnt) severity note;

    wait until ov = '1' for WATCH_NS;
    -- error_partial is registered into err_count on a clock edge; a pulse can be
    -- captured on the SAME edge that asserts out_valid, i.e. AFTER the earlier
    -- post-acceptance check. Re-check here so a late registered pulse is not missed.
    assert err_cnt = 0 report "SMOKE: error_partial fired (check at out_valid)" severity failure;
    if ov /= '1' then
      report "FAIL: no out_valid; state=" & integer'image(state) &
             " cyc=" & integer'image(cyc) & " ep=" & std_logic'image(ep) &
             " err_cnt=" & integer'image(err_cnt) severity failure;
    end if;
    if ob = '1' then bit_i := 1; else bit_i := 0; end if;
    report "GOT dec=" & integer'image(to_integer(od)) & " bit=" & integer'image(bit_i)
      severity note;
    write(l, string'("smoke "));
    write(l, to_integer(od));
    write(l, string'(" "));
    write(l, bit_i);
    writeline(f_out, l);
    file_close(f_out);   -- flush: the TB clock runs forever, no natural end-of-simulation
    assert err_cnt = 0 report "SMOKE: error_partial fired on a correct vector" severity failure;
    assert to_integer(od) = SMOKE_EXP_DEC report "SMOKE decision mismatch" severity error;
    assert bit_i = SMOKE_EXP_BIT report "SMOKE bit mismatch" severity error;
    if to_integer(od) = SMOKE_EXP_DEC and bit_i = SMOKE_EXP_BIT and err_cnt = 0 then
      report "PASS SMOKE" severity note;
    else
      report "FAIL SMOKE" severity failure;
    end if;
    -- final check: covers any error pulse registered after out_valid was sampled
    assert err_cnt = 0 report "SMOKE: error_partial fired (final check)" severity failure;
    done <= true; wait;
  end process;

  watchdog: process
  begin
    wait for WATCH_NS;
    if not done then
      report "FAIL: smoke watchdog expired; state=" & integer'image(state) &
             " cyc=" & integer'image(cyc) & " ep=" & std_logic'image(ep) &
             " err_cnt=" & integer'image(err_cnt)
        severity failure;
    end if;
    wait;
  end process;
end architecture;
