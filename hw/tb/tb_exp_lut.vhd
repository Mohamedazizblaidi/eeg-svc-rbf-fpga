-- tb_exp_lut.vhd -- Stage 3 self-check (research flag, not a diagnosis)
-- Sweeps the full t input range. Expected values are computed from the same
-- ROM constants with an independent integer model of the golden interpolation.
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
use work.weights_pkg.all;
entity tb_exp_lut is end entity;
architecture sim of tb_exp_lut is
  signal clk, rst, en : std_logic := '0';
  signal t : signed(16 downto 0) := (others=>'0');
  signal kq : unsigned(16 downto 0);
  -- independent expected model (integer arithmetic, same rules as golden.py)
  function expected(tv: integer) return integer is
    variable tc, idx, idx2, fr, l0, l1, df, mul, rv : integer;
  begin
    if tv < 0 then tc:=0; elsif tv > 65504 then tc:=65504; else tc:=tv; end if;
    idx := tc / 32; fr := tc mod 32;
    if idx > 2047 then idx2 := 2048; else idx2 := idx+1; end if;
    l0 := to_integer(EXP_LUT_Q(idx)); l1 := to_integer(EXP_LUT_Q(idx2));
    if fr=0 then rv:=l0; else
      df := l1-l0; mul := df*fr;
      -- golden: floor((mul+16)/32) -- implement floor explicitly for negatives
      if mul+16 >= 0 then rv := l0 + (mul+16)/32;
      else rv := l0 - (((-(mul+16))+31)/32); end if;
    end if;
    if rv > 65536 then return 65536; elsif rv < 0 then return 0; else return rv; end if;
  end function;
begin
  clk <= not clk after 5 ns;
  dut: entity work.exp_lut port map(clk,rst,en,t,kq);
  process
    variable errors : integer := 0;
    variable tv : integer;
  begin
    rst<='1'; wait until rising_edge(clk); rst<='0';
    -- corner cases first
    for i in 0 to 7 loop
      case i is
        when 0 => tv:=-100;      when 1 => tv:=0;
        when 2 => tv:=31;        when 3 => tv:=32;         -- exact LUT boundary
        when 4 => tv:=65504;     when 5 => tv:=200000;     -- far beyond t_max
        when 6 => tv:=16;        when others => tv:=65503;
      end case;
      t<=to_signed(tv,17); en<='1'; wait until rising_edge(clk); en<='0';
      wait until rising_edge(clk);
      if to_integer(kq)/=expected(tv) then
        errors:=errors+1;
        report "exp corner mismatch t="&integer'image(tv)&" got "&integer'image(to_integer(kq))&
               " exp "&integer'image(expected(tv)) severity error;
      end if;
    end loop;
    -- full sweep of documented input range
    for tv in 0 to 65504 loop
      t<=to_signed(tv,17); en<='1'; wait until rising_edge(clk); en<='0';
      wait until rising_edge(clk);
      if to_integer(kq)/=expected(tv) then
        errors:=errors+1;
        if errors<10 then report "exp sweep mismatch t="&integer'image(tv) severity error; end if;
      end if;
    end loop;
    if errors=0 then report "PASS exp_lut" severity note; else
      report "FAIL exp_lut errors="&integer'image(errors) severity failure; end if;
    wait;
  end process;
end architecture;
