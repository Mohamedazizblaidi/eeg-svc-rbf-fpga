-- scaler_stage.vhd -- Stage 2
-- Research flag, never a diagnosis, not a medical device.
-- Registered, one-cycle latency: scaled <= sat_signed((raw-mean)*inv >> SHIFT_SCALED, SCALED_W)
-- Bit-exact with golden.py: diff Q10.14, inv Q12.12 -> product Q10.26 (49 bits),
-- arithmetic shift right 15 -> Q4.11, two-sided saturation to 16-bit signed.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity scaler_stage is
  generic (
    DATA_W       : integer := 24;
    INV_W        : integer := 24;
    SCALED_W     : integer := 16;
    SHIFT_SCALED : integer := 15
  );
  port (
    clk    : in  std_logic;
    rst    : in  std_logic;                 -- synchronous
    en     : in  std_logic;
    raw    : in  signed(DATA_W-1 downto 0);
    mean   : in  signed(DATA_W-1 downto 0);
    inv    : in  signed(INV_W-1 downto 0);
    scaled : out signed(SCALED_W-1 downto 0)
  );
end entity;

architecture rtl of scaler_stage is
  -- Use to_signed instead of a generic-indexed aggregate: GHDL requires locally
  -- static aggregate choices, while Vivado accepts the generic index form.
  constant SAT_MAX : signed(SCALED_W-1 downto 0) := to_signed(2**(SCALED_W-1)-1, SCALED_W);
  constant SAT_MIN : signed(SCALED_W-1 downto 0) := to_signed(-2**(SCALED_W-1), SCALED_W);
begin
  process(clk)
    variable diff_v : signed(DATA_W downto 0);        -- 25 bits
    variable prod_v : signed(DATA_W+INV_W downto 0);  -- 49 bits
    variable sh_v   : signed(DATA_W+INV_W downto 0);
  begin
    if rising_edge(clk) then
      if rst = '1' then
        scaled <= (others => '0');
      elsif en = '1' then
        diff_v := resize(raw, diff_v'length) - resize(mean, diff_v'length);
        prod_v := diff_v * inv;                       -- 1 DSP48 intended
        sh_v   := shift_right(prod_v, SHIFT_SCALED);  -- arithmetic floor shift
        if sh_v > to_signed(2**(SCALED_W-1)-1, sh_v'length) then
          scaled <= SAT_MAX;
        elsif sh_v < -to_signed(2**(SCALED_W-1), sh_v'length) then
          scaled <= SAT_MIN;
        else
          scaled <= resize(sh_v, SCALED_W);
        end if;
      end if;
    end if;
  end process;
end architecture;
