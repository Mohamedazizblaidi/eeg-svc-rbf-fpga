-- tb_scaler_stage.vhd -- Stage 3 self-check (research flag, not a diagnosis)
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity tb_scaler_stage is end entity;
architecture sim of tb_scaler_stage is
  signal clk, rst, en : std_logic := '0';
  signal raw, mean, inv : signed(23 downto 0) := (others=>'0');
  signal scaled : signed(15 downto 0);
  type case_t is array(0 to 4, 0 to 2) of integer;
  constant C : case_t := ((1000, 0, 4096),        -- normal
                          (100000, 0, 4096),      -- overflow -> +sat
                          (-100000, 0, 4096),     -- negative -> -sat
                          (1000, 1000, 4096),     -- zero diff
                          (-3, 0, 2048));         -- negative rounding
begin
  clk <= not clk after 5 ns;
  dut: entity work.scaler_stage port map(clk,rst,en,raw,mean,inv,scaled);
  process
    variable errors : integer := 0;
    variable diff, prod, shv, exp : integer;
  begin
    rst<='1'; wait until rising_edge(clk); rst<='0';
    for i in 0 to 4 loop
      raw<=to_signed(C(i,0),24); mean<=to_signed(C(i,1),24); inv<=to_signed(C(i,2),24);
      en<='1'; wait until rising_edge(clk); en<='0';
      wait until rising_edge(clk);
      diff := C(i,0)-C(i,1); prod := diff*C(i,2); shv := prod / 32768; -- >>15 floor approx
      if shv > 32767 then exp:=32767; elsif shv < -32768 then exp:=-32768; else exp:=shv; end if;
      if to_integer(scaled)/=exp then
        errors:=errors+1;
        report "scaler mismatch case "&integer'image(i)&" got "&integer'image(to_integer(scaled))&
               " exp "&integer'image(exp) severity error;
      end if;
    end loop;
    if errors=0 then report "PASS scaler_stage" severity note; else report "FAIL scaler_stage" severity failure; end if;
    wait;
  end process;
end architecture;
