library ieee;
use ieee.std_logic_1164.all;
entity tb_top is end entity;
architecture sim of tb_top is
begin
  uut : entity work.tb_svc_rbf_infer
    generic map (
      N_LANES_G => 8, N_FEATURES_G => 30, N_SV_G => 60, N_VECTORS_G => 20,
      INTERCEPT_Q_G => -24092569, THRESHOLD_Q_G => -814237,
      CLK_NS => 10.0,
      VEC_FILE => "vectors.txt", OUT_FILE => "out.txt", STATUS_FILE => "status.txt",
      REPORT_FSM => false, DEBUG_TAPS => false);
end architecture;
