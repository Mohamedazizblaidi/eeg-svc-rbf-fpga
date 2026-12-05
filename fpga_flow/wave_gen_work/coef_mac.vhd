-- coef_mac.vhd -- Stage 2
-- Research flag, never a diagnosis, not a medical device.
-- acc += dual_i * kq; dual Q8.8 signed (16b), kq Q0.16 unsigned (17b),
-- product Q8.24 (33b), accumulated in 48-bit signed (Q8.24).
-- No saturation until FINISH, matching golden.py.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity coef_mac is
  generic (
    COEF_W : integer := 16;
    LUT_W  : integer := 17;
    ACC_W  : integer := 48
  );
  port (
    clk  : in  std_logic;
    rst  : in  std_logic;
    clr  : in  std_logic;                    -- per-vector clear (not global reset)
    en   : in  std_logic;
    coef : in  signed(COEF_W-1 downto 0);
    kq   : in  unsigned(LUT_W-1 downto 0);
    acc  : out signed(ACC_W-1 downto 0)
  );
end entity;

architecture rtl of coef_mac is
  signal acc_r : signed(ACC_W-1 downto 0) := (others => '0');
begin
  process(clk)
    -- kq is UNSIGNED Q0.16 (1.0 = 65536). A bare signed(kq) reinterprets
    -- bit 16 as a sign, so every kq >= 32768 becomes NEGATIVE. Zero-extend
    -- by one bit first so the value stays positive (0 .. 131071).
    variable kq_v : signed(LUT_W downto 0);                -- 18 bits
    variable p_v  : signed(COEF_W+LUT_W downto 0);         -- 16+18 = 34 bits
  begin
    if rising_edge(clk) then
      if rst = '1' or clr = '1' then
        acc_r <= (others => '0');
      elsif en = '1' then
        kq_v := signed(resize(kq, kq_v'length));
        p_v  := coef * kq_v;                                -- 16 x 18 = 34 bits
        acc_r <= acc_r + resize(p_v, ACC_W);
      end if;
    end if;
  end process;
  acc <= acc_r;
end architecture;
