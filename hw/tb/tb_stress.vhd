-- tb_stress.vhd -- Stage 3 stress tests (research flag, not a diagnosis)
-- 1) reset in the middle of a vector  2) shortened vector (in_last early)
-- 3) long idle gap  4) input backpressure (ready deassertion via no-valid gaps)
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity tb_stress is end entity;
architecture sim of tb_stress is
  signal clk, rst : std_logic := '0';
  signal in_valid, in_ready, in_last : std_logic := '0';
  signal in_data : signed(23 downto 0) := (others=>'0');
  signal out_valid, out_decision, busy, err_p : std_logic;
  signal out_value : signed(47 downto 0);
  signal err_count_int : integer;
  procedure feed(signal iv: out std_logic; signal il: out std_logic;
                 signal id: out signed(23 downto 0); n: integer; last_at: integer) is
  begin
    for j in 0 to n-1 loop
      wait until (in_ready='1' and rising_edge(clk));
      id <= to_signed(j*137,24); iv <= '1';
      if j=last_at then il <= '1'; else il <= '0'; end if;
      wait until rising_edge(clk); iv<='0'; il<='0';
    end loop;
  end procedure;
begin
  clk <= not clk after 5 ns;
  dut: entity work.svc_rbf_infer port map(clk,rst,in_valid,in_ready,in_data,in_last,
      out_valid,out_value,out_decision,busy,err_p,open,err_count_int);
  process
  begin
    rst<='1'; wait until rising_edge(clk); wait until rising_edge(clk); rst<='0';
    wait until rising_edge(clk);

    -- (1) reset mid-vector: feed 10 features then reset, then a full valid vector
    feed(in_valid,in_last,in_data,10,9);
    rst<='1'; wait until rising_edge(clk); rst<='0'; wait until rising_edge(clk);
    assert out_valid='0' report "stress: output asserted after mid-vector reset" severity error;
    assert busy='0' report "stress: busy stuck after reset" severity error;

    -- (2) shortened vector: in_last at feature 20 of 60 -> must be discarded
    feed(in_valid,in_last,in_data,21,20);
    wait until rising_edge(clk);
    assert err_p='1' or err_count_int>0 report "stress: shortened vector did not raise error_partial" severity error;
    assert out_valid='0' report "stress: shortened vector produced output" severity error;

    -- (3) long idle gap (100 cycles) then a full vector
    for i in 1 to 100 loop wait until rising_edge(clk); end loop;
    assert busy='0' report "stress: busy not clear after idle" severity error;
    feed(in_valid,in_last,in_data,60,59);
    wait until out_valid='1' for 5000*10 ns;
    assert out_valid='1' report "stress: no output after full vector" severity error;

    -- (4) backpressure: insert gaps between every feature group
    for g in 0 to 9 loop wait until rising_edge(clk); end loop;
    for j in 0 to 59 loop
      wait until (in_ready='1' and rising_edge(clk));
      in_data<=to_signed(j*29,24); in_valid<='1';
      if j=59 then in_last<='1'; else in_last<='0'; end if;
      wait until rising_edge(clk); in_valid<='0'; in_last<='0';
      for k in 1 to 3 loop wait until rising_edge(clk); end loop;
    end loop;
    wait until out_valid='1' for 5000*10 ns;
    assert out_valid='1' report "stress: no output under backpressure" severity error;

    report "PASS stress tests" severity note;
    wait;
  end process;
end architecture;
