-- tb_scaler_unit.vhd -- isolate scaler_stage arithmetic
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity tb_scaler_unit is end entity;

architecture sim of tb_scaler_unit is
  signal clk  : std_logic := '0';
  signal rst  : std_logic := '1';
  signal en   : std_logic := '0';
  signal raw  : signed(23 downto 0) := (others => '0');
  signal mean : signed(23 downto 0) := (others => '0');
  signal inv  : signed(23 downto 0) := (others => '0');
  signal scaled : signed(15 downto 0);
begin
  clk <= not clk after 5 ns;

  dut : entity work.scaler_stage
    generic map (DATA_W => 24, INV_W => 24, SCALED_W => 16, SHIFT_SCALED => 15)
    port map (clk => clk, rst => rst, en => en, raw => raw, mean => mean,
              inv => inv, scaled => scaled);

  process
  begin
    wait until rising_edge(clk); wait until rising_edge(clk);
    rst <= '0'; wait until rising_edge(clk);

    -- vector 0 feature 0: expect -581
    raw <= to_signed(76560,24); mean <= to_signed(78383,24); inv <= to_signed(10441,24);
    en <= '1'; wait until rising_edge(clk); wait for 1 ns;
    report "F0 raw=76560 mean=78383 inv=10441 scaled=" & integer'image(to_integer(scaled)) severity note;
    en <= '0'; wait until rising_edge(clk);

    -- vector 0 feature 1: expect 635
    raw <= to_signed(3998,24); mean <= to_signed(3259,24); inv <= to_signed(28184,24);
    en <= '1'; wait until rising_edge(clk); wait for 1 ns;
    report "F1 raw=3998 mean=3259 inv=28184 scaled=" & integer'image(to_integer(scaled)) severity note;
    en <= '0'; wait until rising_edge(clk);

    -- vector 0 feature 2: expect -978
    raw <= to_signed(10109,24); mean <= to_signed(12246,24); inv <= to_signed(14982,24);
    en <= '1'; wait until rising_edge(clk); wait for 1 ns;
    report "F2 raw=10109 mean=12246 inv=14982 scaled=" & integer'image(to_integer(scaled)) severity note;
    en <= '0'; wait until rising_edge(clk);

    -- vector 0 feature 5: expect 3903
    raw <= to_signed(819200,24); mean <= to_signed(192271,24); inv <= to_signed(204,24);
    en <= '1'; wait until rising_edge(clk); wait for 1 ns;
    report "F5 raw=819200 mean=192271 inv=204 scaled=" & integer'image(to_integer(scaled)) severity note;
    en <= '0'; wait until rising_edge(clk);

    wait;
  end process;
end architecture;
