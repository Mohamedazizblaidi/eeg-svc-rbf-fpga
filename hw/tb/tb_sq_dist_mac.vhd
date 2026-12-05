-- tb_sq_dist_mac.vhd -- Stage 3 self-check (research flag, not a diagnosis)
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity tb_sq_dist_mac is end entity;
architecture sim of tb_sq_dist_mac is
  signal clk, rst, clr, en : std_logic := '0';
  signal x, sv : signed(15 downto 0) := (others=>'0');
  signal acc : signed(39 downto 0);
begin
  clk <= not clk after 5 ns;
  dut: entity work.sq_dist_mac port map(clk,rst,clr,en,x,sv,acc);
  process
    variable exp : integer := 0;
    procedure step(xv,svv: integer; clear: std_logic) is
    begin
      clr<=clear; en<='1'; x<=to_signed(xv,16); sv<=to_signed(svv,16);
      wait until rising_edge(clk);
    end procedure;
  begin
    rst<='1'; wait until rising_edge(clk); rst<='0';
    -- normal accumulation: (10-3)^2 + (-4-5)^2 = 49+81 = 130
    step(10,3,'1'); step(-4,5,'0'); wait until rising_edge(clk);
    assert to_integer(acc)=130 report "sq normal failed" severity error;
    -- large values: (16000-(-16000))^2 = 1.024e9, fits 40-bit
    step(16000,-16000,'1'); wait until rising_edge(clk);
    exp := 32000*32000;
    assert to_integer(acc)=exp report "sq large failed" severity error;
    -- zero difference
    step(7,7,'1'); wait until rising_edge(clk);
    assert to_integer(acc)=0 report "sq zero failed" severity error;
    report "PASS sq_dist_mac" severity note;
    wait;
  end process;
end architecture;
