library ieee;
use ieee.std_logic_1164.all;
entity tb_wave is end entity;
architecture sim of tb_wave is
begin
  uut : entity work.tb_svc_rbf_infer
    generic map (N_LANES_G => 8, N_FEATURES_G => 60, N_SV_G => 60,
      N_VECTORS_G => 3, CLK_NS => 10.0,
      VEC_FILE => "multivector_B_L8_vectors.txt",
      OUT_FILE => "out.txt", STATUS_FILE => "status.txt",
      REPORT_FSM => false, DEBUG_TAPS => false);
end architecture;
