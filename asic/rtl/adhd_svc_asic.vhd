-- adhd_svc_asic.vhd -- clean ASIC top wrapper for the SVC-RBF inference core
-- Research flag, never a diagnosis, not a medical device.
--
-- This wrapper removes the FPGA/board-only features of the original design:
--   * no UART framing (top_uart.vhd is FPGA-board specific)
--   * no debug taps (DEBUG_TAPS => false removes the min/max debug logic)
--   * only the functional streaming interface is exposed
-- The arithmetic and state machine are the already-verified core in ../../hw/rtl.
--
-- Compile order:
--   ghdl -a --std=08 ../../hw/rtl/weights_pkg.vhd
--   ghdl -a --std=08 ../../hw/rtl/scaler_stage.vhd
--   ghdl -a --std=08 ../../hw/rtl/sq_dist_mac.vhd
--   ghdl -a --std=08 ../../hw/rtl/exp_lut.vhd
--   ghdl -a --std=08 ../../hw/rtl/coef_mac.vhd
--   ghdl -a --std=08 ../../hw/rtl/controller.vhd
--   ghdl -a --std=08 ../../hw/rtl/svc_rbf_infer.vhd
--   ghdl -a --std=08 adhd_svc_asic.vhd

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity adhd_svc_asic is
  generic (
    -- Architecture B (8 lanes) is the default. Set to 1 for the
    -- area-minimal Architecture A; both are bit-exact.
    N_LANES : integer := 8
  );
  port (
    clk                : in  std_logic;
    rst                : in  std_logic;  -- synchronous, active high
    in_valid           : in  std_logic;
    in_ready           : out std_logic;
    in_data            : in  signed(23 downto 0);  -- raw Q10.14
    in_last            : in  std_logic;
    out_valid          : out std_logic;
    out_decision_value : out signed(47 downto 0);  -- Q8.24
    out_decision       : out std_logic;            -- '1' = ADHD side of threshold
    busy               : out std_logic;
    error_partial      : out std_logic
  );
end entity adhd_svc_asic;

architecture rtl of adhd_svc_asic is
begin

  u_core : entity work.svc_rbf_infer
    generic map (
      N_LANES    => N_LANES,
      DEBUG_TAPS => false,
      ROM_STYLE  => "block"
    )
    port map (
      clk                => clk,
      rst                => rst,
      in_valid           => in_valid,
      in_ready           => in_ready,
      in_data            => in_data,
      in_last            => in_last,
      out_valid          => out_valid,
      out_decision_value => out_decision_value,
      out_decision       => out_decision,
      busy               => busy,
      error_partial      => error_partial
      -- Debug ports are intentionally left unconnected. With
      -- DEBUG_TAPS => false they are tied off inside the core and are
      -- removed by synthesis.
    );

end architecture rtl;
