-- Synthetic smoke vector; all inputs are zero.
-- Research flag, never a diagnosis, not a medical device.
library ieee;
use ieee.std_logic_1164.all;
package smoke_consts_pkg is
  type int_arr_t is array (0 to 59) of integer;
  constant SMOKE_VECTOR_ID : string := "synthetic:all_zero";
  constant SMOKE_VEC      : int_arr_t := (
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
  constant SMOKE_EXP_DEC  : integer := -30735621;
  constant SMOKE_EXP_BIT  : integer := 0;
end package;
