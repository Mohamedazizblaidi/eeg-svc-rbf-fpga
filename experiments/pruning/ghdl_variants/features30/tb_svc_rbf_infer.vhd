-- tb_svc_rbf_infer.vhd -- Stage 3, main self-checking testbench
-- Research flag, never a diagnosis, not a medical device.
-- Reads hw/vectors/test_vectors.txt (textio), drives the core with valid/ready
-- gaps and back-to-back vectors, writes hw/build/sim_out.txt in the same format,
-- reports per-vector cycles (first input -> out_valid), and asserts PASS/FAIL.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;
use ieee.std_logic_textio.all;
use work.weights_pkg.all;

entity tb_svc_rbf_infer is
  generic (
    N_LANES_G    : integer := 8;
    N_FEATURES_G : integer := 60;
    N_SV_G       : integer := 60;
    N_VECTORS_G  : integer := 2146;
    CLK_NS       : real    := 10.0;
    VEC_FILE     : string := "vectors/tb_input.txt";  -- numeric fields of test_vectors.txt
    OUT_FILE     : string := "build/sim_out.txt";
    STATUS_FILE  : string := "build/sim_status.txt";
    REPORT_FSM   : boolean := false;  -- gate verbose FSM trace (off for 2146-vector runs)
    DEBUG_TAPS   : boolean := true;   -- forward to DUT; false speeds up verification runs
    INTERCEPT_Q_G : integer := -30735621;
    THRESHOLD_Q_G : integer := -814237
  );
end entity;

architecture sim of tb_svc_rbf_infer is
  -- cycle budget from STAGE_2.md (per vector); total = N_VECTORS * budget + gap allowance
  constant G           : integer := (N_FEATURES_G + N_LANES_G - 1) / N_LANES_G;
  constant CYC_PER_VEC : integer := 1 + N_FEATURES_G + (N_FEATURES_G+1) + N_SV_G*(G+2) + 1;
  constant CYC_TOTAL   : integer := N_VECTORS_G * CYC_PER_VEC + N_VECTORS_G*7 + 100;
  constant WATCH_NS_INT: integer := integer(3.0 * real(CYC_TOTAL) * CLK_NS);
  constant WATCH_NS    : time := WATCH_NS_INT * 1 ns;
  constant CLK_HALF    : time := integer(CLK_NS/2.0) * 1 ns;

  signal clk, rst : std_logic := '0';
  signal in_valid, in_ready, in_last : std_logic := '0';
  signal in_data : signed(23 downto 0) := (others => '0');
  signal out_valid, out_decision, busy, error_partial : std_logic;
  signal dbg_state : integer range 0 to 6;
  signal err_count : integer;
  signal out_decision_value : signed(47 downto 0);
  signal cycle_cnt : integer := 0;
  signal run_done : boolean := false;

begin
  clk <= not clk after CLK_HALF;

  dut : entity work.svc_rbf_infer
    generic map (N_LANES => N_LANES_G, N_FEATURES => N_FEATURES_G, N_SV_G => N_SV_G, DEBUG_TAPS => DEBUG_TAPS, INTERCEPT_Q_G => INTERCEPT_Q_G, THRESHOLD_Q_G => THRESHOLD_Q_G)
    port map (clk => clk, rst => rst, in_valid => in_valid, in_ready => in_ready,
      in_data => in_data, in_last => in_last, out_valid => out_valid,
      out_decision_value => out_decision_value, out_decision => out_decision,
      busy => busy, error_partial => error_partial, dbg_state => dbg_state,
      err_count => err_count);

  -- free-running cycle counter
  process(clk) begin
    if rising_edge(clk) then cycle_cnt <= cycle_cnt + 1; end if;
  end process;

  -- main stimulus / checker -------------------------------------------------
  process
    file f_in  : text open read_mode  is VEC_FILE;
    file f_out : text open write_mode is OUT_FILE;
    file f_st  : text open write_mode is STATUS_FILE;
    variable l : line;
    variable st : line;
    variable exp_val : integer;
    variable exp_bit : integer;
    variable rv : integer;
    variable gap : integer := 0;
    variable start_cycle, end_cycle, latency : integer := 0;
    variable errors : integer := 0;
    variable nvec : integer := 0;
    variable lat_min, lat_max, lat_sum : integer := 0;
    variable bit_i : integer := 0;
  begin
    report "MAIN BUDGET: N_LANES=" & integer'image(N_LANES_G) &
           " G=" & integer'image(G) &
           " cycles/vector=" & integer'image(CYC_PER_VEC) &
           " vectors=" & integer'image(N_VECTORS_G) &
           " watchdog=" & time'image(WATCH_NS) severity note;
    rst <= '1'; in_valid <= '0'; in_last <= '0';
    wait until rising_edge(clk); wait until rising_edge(clk);
    rst <= '0';
    wait until rising_edge(clk);

    while not endfile(f_in) loop
      readline(f_in, l);
      if l'length > 0 and l(1) /= '#' then
        read(l, exp_val);       -- expected decision_q
        read(l, exp_bit);       -- expected decision bit
        -- inject realistic gaps: 0,1,3,7,0,1,... (backpressure / idle)
        gap := (nvec mod 5);
        case gap is
          when 1 => wait until rising_edge(clk);
          when 3 => wait until rising_edge(clk); wait until rising_edge(clk);
                    wait until rising_edge(clk);
          when 7 => for i in 1 to 7 loop wait until rising_edge(clk); end loop;
          when others => null;
        end case;

        -- feed 60 features; wait for ready each cycle (handshake)
        -- handshake-driven: advance ONLY when in_valid AND in_ready are both '1'
        -- at a rising edge. Never advance on a fixed schedule.
        for j in 0 to N_FEATURES_G-1 loop
          wait until (in_ready = '1' and rising_edge(clk));  -- wait for ready at edge
          wait for 1 ns;                         -- drive shortly AFTER the edge (no delta race)
          if j = 0 then start_cycle := cycle_cnt; end if;
          read(l, rv);
          in_data <= to_signed(rv, 24);
          in_valid <= '1';
          if j = N_FEATURES_G-1 then in_last <= '1'; else in_last <= '0'; end if;
          wait until (in_valid = '1' and in_ready = '1' and rising_edge(clk)); -- acceptance
          in_valid <= '0'; in_last <= '0';
        end loop;
        assert err_count = 0 report "error_partial fired on correctly framed vector " &
          integer'image(nvec) severity failure;

        -- wait for result (allow generous bound: 5000 cycles)
        wait until out_valid = '1' for CYC_PER_VEC * integer(CLK_NS) * 3 * 1 ns;
        -- err_count is registered: a framing-error pulse can be captured on the
        -- same clock edge that asserts out_valid, AFTER the post-acceptance check.
        assert err_count = 0 report "error_partial fired at out_valid, vector " &
          integer'image(nvec) severity failure;
        assert out_valid = '1' report
          "TIMEOUT waiting for out_valid; busy=" & std_logic'image(busy) &
          " ready=" & std_logic'image(in_ready) &
          " valid=" & std_logic'image(in_valid) &
          " error_partial=" & std_logic'image(error_partial) &
          " fsm_state=" & integer'image(dbg_state) &
          " vec=" & integer'image(nvec)
          severity failure;
        end_cycle := cycle_cnt;
        latency := end_cycle - start_cycle;
        if latency < 0 then latency := latency + 100000; end if;

        if out_decision='1' then bit_i:=1; else bit_i:=0; end if;
        -- write sim_out.txt in the same field order (id replaced by vec index)
        write(l, string'("vec") & integer'image(nvec));
        write(l, string'(" ")); write(l, to_integer(out_decision_value));
        write(l, string'(" ")); write(l, bit_i);
        for j in 0 to 59 loop
          -- raw inputs are not stored here; write zeros to keep field count
          write(l, string'(" 0"));
        end loop;
        writeline(f_out, l);
        if to_integer(out_decision_value) /= exp_val or
           bit_i /= exp_bit then
          errors := errors + 1;
          report "MISMATCH vec " & integer'image(nvec) & " got " &
                 integer'image(to_integer(out_decision_value)) & "/" &
                 integer'image(bit_i) & " expected " &
                 integer'image(exp_val) & "/" & integer'image(exp_bit)
            severity failure;   -- fail fast: stop at first mismatch
        end if;

        if nvec = 0 then lat_min := latency; lat_max := latency;
        else
          if latency < lat_min then lat_min := latency; end if;
          if latency > lat_max then lat_max := latency; end if;
        end if;
        lat_sum := lat_sum + latency;
        nvec := nvec + 1;
      end if;
    end loop;
    -- CRITICAL: the testbench clock runs forever, so the simulator never reaches
    -- its natural end and textio buffers would never be flushed. Explicitly
    -- close the output file so sim_out.txt is on disk before PASS is reported.
    file_close(f_out);

    wait until rising_edge(clk);
    report "VECTORS=" & integer'image(nvec) &
           " MISMATCHES=" & integer'image(errors) &
           " LATENCY_MIN=" & integer'image(lat_min) &
           " LATENCY_MEAN=" & integer'image(lat_sum / nvec) &
           " LATENCY_MAX=" & integer'image(lat_max) severity note;
    if errors = 0 and nvec > 0 and err_count = 0 then
      report "PASS: bit-exact against golden vectors" severity note;
      write(st, string'("PASS ")); write(st, nvec);
      write(st, string'(" 0"));
      write(st, string'(" ")); write(st, err_count);
    else
      write(st, string'("FAIL ")); write(st, nvec);
      write(st, string'(" ")); write(st, errors);
      write(st, string'(" ")); write(st, err_count);
    end if;
    writeline(f_st, st);
    file_close(f_st);
    -- final check: covers any registered error pulse after the last out_valid
    assert err_count = 0 report "error_partial fired (final check); count=" &
      integer'image(err_count) severity failure;
    run_done <= true;
    wait;
  end process;

  -- Stage 3 fix: FSM state monitor (0=IDLE 1=LOAD 2=SCALE 3=SV_LOOP 4=EXP 5=ACC 6=FINISH)
  state_mon: process
    variable prev : integer := -1;
  begin
    wait until rising_edge(clk);
    if dbg_state /= prev then
      if REPORT_FSM then
        report "FSM state=" & integer'image(dbg_state) &
               " cycle=" & integer'image(cycle_cnt) &
               " in_valid=" & std_logic'image(in_valid) &
               " in_last=" & std_logic'image(in_last) &
               " error_partial=" & std_logic'image(error_partial)
          severity note;
      end if;
      prev := dbg_state;
    end if;
  end process;

  -- Stage E / Stage 3 fix: hard maximum simulated time; a hang can never block the chain.
  watchdog: process
  begin
    wait for WATCH_NS;
    if not run_done then
      report "FAIL: watchdog expired (" & time'image(WATCH_NS) & "); state=" &
             integer'image(dbg_state) & " cycle=" & integer'image(cycle_cnt) &
             " err_cnt=" & integer'image(err_count)
        severity failure;
    end if;
    wait;
  end process;
end architecture;
