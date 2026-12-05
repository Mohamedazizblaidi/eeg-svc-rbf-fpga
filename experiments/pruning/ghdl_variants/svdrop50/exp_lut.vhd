-- exp_lut.vhd -- Stage 2
-- Research flag, never a diagnosis, not a medical device.
-- exp(-t) ROM with optional linear interpolation. Bit-exact with golden.py:
--   t clamped to [0, 65504]; idx = t >> 5; frac = t mod 32
--   k = LUT[idx] + floor(( (LUT[idx+1]-LUT[idx])*frac + 16 ) / 32)
--   clamp to [0, 65536]. LUT = 2049 x 17-bit unsigned (Q0.16, 1.0 = 65536).
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.weights_pkg.all;

entity exp_lut is
  generic (
    T_W         : integer := T_BITS;
    LUT_W_G     : integer := 17;
    LUT_DEPTH_G : integer := LUT_DEPTH;
    LUT_SHIFT   : integer := 5;
    INTERPOLATE : boolean := true;
    ROM_STYLE_G : string  := "block"
  );
  port (
    clk   : in  std_logic;
    rst   : in  std_logic;
    en    : in  std_logic;
    t     : in  signed(T_W-1 downto 0);
    k_out : out unsigned(LUT_W_G-1 downto 0);
    dbg_idx  : out integer;
    dbg_frac : out integer;
    dbg_l0   : out integer;
    dbg_sh   : out integer;
    dbg_rv   : out integer;
    dbg_tc   : out integer;
    dbg_branch : out integer
  );
end entity;

architecture rtl of exp_lut is
  signal k_r     : unsigned(LUT_W_G-1 downto 0) := (others => '0');
  signal lut_rom : lut_array_t := EXP_LUT_Q;
  attribute rom_style : string;
  attribute rom_style of lut_rom : signal is ROM_STYLE_G;
begin
  process(clk)
    variable tc_v   : signed(T_W-1 downto 0);
    variable idx_v  : integer range 0 to LUT_DEPTH_G-1;
    variable idx2_v : integer range 0 to LUT_DEPTH_G-1;
    variable frac_v : signed(LUT_SHIFT downto 0);
    variable l0_v   : signed(LUT_W_G downto 0);
    variable l1_v   : signed(LUT_W_G downto 0);
    variable diff_v : signed(LUT_W_G+1 downto 0);
    variable mul_v  : signed(LUT_W_G+7 downto 0);
    variable rv_v   : signed(LUT_W_G+1 downto 0);
    variable sh_v   : signed(LUT_W_G+7 downto 0);
    constant ONE_Q  : integer := 2**16;
  begin
    if rising_edge(clk) then
      if rst = '1' then
        k_r <= (others => '0');
      elsif en = '1' then
        if t < 0 then
          tc_v := (others => '0');
        elsif t > to_signed(65504, T_W) then
          tc_v := to_signed(65504, T_W);
        else
          tc_v := t;
        end if;
        idx_v  := to_integer(tc_v(T_W-1 downto LUT_SHIFT));
        frac_v := signed('0' & tc_v(LUT_SHIFT-1 downto 0));
        if idx_v > LUT_DEPTH_G-2 then
          idx2_v := LUT_DEPTH_G-1;
        else
          idx2_v := idx_v + 1;
        end if;
        l0_v := signed(resize(lut_rom(idx_v), LUT_W_G+1));
        l1_v := signed(resize(lut_rom(idx2_v), LUT_W_G+1));
        sh_v := (others => '0');
        if INTERPOLATE and frac_v /= 0 then
          diff_v := resize(l1_v - l0_v, diff_v'length);
          mul_v  := diff_v * frac_v;
          sh_v   := shift_right(mul_v + to_signed(2**(LUT_SHIFT-1), mul_v'length), LUT_SHIFT);
          rv_v   := resize(l0_v, rv_v'length) + resize(sh_v, rv_v'length);
        else
          rv_v := resize(l0_v, rv_v'length);
        end if;
        -- rv_v = 65536 (== ONE_Q, the self-match kernel) must produce the
        -- 17-bit pattern 1_0000_0000_0000_0000. XSim 2018.2 mis-resolves
        -- resize(signed(65536), 17) to zero, so force the exact boundary into
        -- the explicit to_unsigned branch via >=.
        if rv_v >= to_signed(ONE_Q, rv_v'length) then
          k_r <= to_unsigned(ONE_Q, LUT_W_G);
          dbg_branch <= 1;
        elsif rv_v < 0 then
          k_r <= (others => '0');
          dbg_branch <= 2;
        else
          k_r <= unsigned(resize(rv_v, LUT_W_G));
          dbg_branch <= 3;
        end if;
        dbg_tc   <= to_integer(tc_v);
        dbg_idx  <= idx_v;
        dbg_frac <= to_integer(frac_v);
        dbg_l0   <= to_integer(l0_v);
        dbg_sh   <= to_integer(sh_v);
        dbg_rv   <= to_integer(rv_v);
      end if;
    end if;
  end process;
  k_out <= k_r;
end architecture;
