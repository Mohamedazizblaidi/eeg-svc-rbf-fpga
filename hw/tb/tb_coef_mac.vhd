-- tb_coef_mac.vhd -- Stage 3 self-check (research flag, not a diagnosis)
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity tb_coef_mac is end entity;
architecture sim of tb_coef_mac is
  signal clk, rst, en : std_logic := '0';
  signal coef : signed(15 downto 0) := (others=>'0');
  signal kq : unsigned(16 downto 0) := (others=>'0');
  signal acc : signed(47 downto 0);
begin
  clk <= not clk after 5 ns;
  dut: entity work.coef_mac port map(clk,rst,en,coef,kq,acc);
  process
    procedure step(c,k: integer) is begin
      coef<=to_signed(c,16); kq<=to_unsigned(k,17); en<='1'; wait until rising_edge(clk); en<='0';
    end procedure;
  begin
    rst<='1'; wait until rising_edge(clk); rst<='0';
    step(100,65536); wait until rising_edge(clk);
    assert to_integer(acc)=100*65536 report "coef basic failed" severity error;
    step(-8046,65536); wait until rising_edge(clk);
    assert to_integer(acc)=100*65536-8046*65536 report "coef negative failed" severity error;
    step(32767,65536); wait until rising_edge(clk);
    assert to_integer(acc)=(100-8046+32767)*65536 report "coef large failed" severity error;
    step(0,0); wait until rising_edge(clk);
    assert to_integer(acc)=(100-8046+32767)*65536 report "coef zero failed" severity error;
    report "PASS coef_mac" severity note;
    wait;
  end process;
end architecture;
