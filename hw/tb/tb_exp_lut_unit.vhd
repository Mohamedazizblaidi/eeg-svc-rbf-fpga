-- tb_exp_lut_unit.vhd -- isolate exp_lut at t=0 (kernel must be 65536)
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity tb_exp_lut_unit is end entity;

architecture sim of tb_exp_lut_unit is
  signal clk  : std_logic := '0';
  signal rst  : std_logic := '1';
  signal en   : std_logic := '0';
  signal t    : signed(16 downto 0) := (others => '0');
  signal kout : unsigned(16 downto 0);
  signal d_idx, d_frac, d_l0, d_sh, d_rv, d_tc, d_branch : integer;
begin
  clk <= not clk after 5 ns;

  dut : entity work.exp_lut
    generic map (T_W => 17, LUT_W_G => 17, LUT_DEPTH_G => 2049,
                 LUT_SHIFT => 5, INTERPOLATE => true, ROM_STYLE_G => "block")
    port map (clk => clk, rst => rst, en => en, t => t, k_out => kout,
              dbg_idx => d_idx, dbg_frac => d_frac, dbg_l0 => d_l0,
              dbg_sh => d_sh, dbg_rv => d_rv, dbg_tc => d_tc,
              dbg_branch => d_branch);

  process
    procedure drive(tv : integer; nm : string) is
    begin
      t <= to_signed(tv,17); en <= '1';
      wait until rising_edge(clk); wait for 1 ns;
      report nm & " t=" & integer'image(tv) & " k=" & integer'image(to_integer(kout)) &
             " tc=" & integer'image(d_tc) & " idx=" & integer'image(d_idx) &
             " frac=" & integer'image(d_frac) & " l0=" & integer'image(d_l0) &
             " sh=" & integer'image(d_sh) & " rv=" & integer'image(d_rv) &
             " br=" & integer'image(d_branch)
        severity note;
      en <= '0'; wait until rising_edge(clk);
    end procedure;
  begin
    wait until rising_edge(clk); wait until rising_edge(clk);
    rst <= '0'; wait until rising_edge(clk);

    drive(0,    "T0");
    drive(1,    "T1");
    drive(1770, "T1770");
    drive(65535,"TMAX");
    drive(0,    "T0B");
    wait;
  end process;
end architecture;
