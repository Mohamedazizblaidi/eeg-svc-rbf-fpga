-- sq_dist_mac.vhd -- Stage 2
-- Research flag, never a diagnosis, not a medical device.
-- One lane of the squared-distance accumulator:
--   d = resize(x) - resize(sv);  acc += d*d   (40-bit, 2^-22 units)
-- Integer accumulation is associative, so N_LANES partial sums added at the
-- end equal the single sequential accumulator in golden.py exactly.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity sq_dist_mac is
  generic (
    SV_W  : integer := 16;
    ACC_W : integer := 40
  );
  port (
    clk  : in  std_logic;
    rst  : in  std_logic;                    -- synchronous
    clr  : in  std_logic;                    -- clear at the start of each SV
    en   : in  std_logic;
    x    : in  signed(SV_W-1 downto 0);
    sv   : in  signed(SV_W-1 downto 0);
    acc  : out signed(ACC_W-1 downto 0)
  );
end entity;

architecture rtl of sq_dist_mac is
  signal acc_r : signed(ACC_W-1 downto 0) := (others => '0');
begin
  process(clk)
    variable d_v  : signed(SV_W downto 0);          -- 17 bits
    variable d2_v : signed(2*SV_W+1 downto 0);      -- 34 bits
  begin
    if rising_edge(clk) then
      if rst = '1' or clr = '1' then
        acc_r <= (others => '0');
      elsif en = '1' then
        d_v  := resize(x, d_v'length) - resize(sv, d_v'length);
        d2_v := d_v * d_v;                          -- 1 DSP48 intended per lane
        acc_r <= acc_r + resize(d2_v, ACC_W);
      end if;
    end if;
  end process;
  acc <= acc_r;  -- multiplier d*d infers one DSP48 per lane; adder uses fabric/DSL
end architecture;
