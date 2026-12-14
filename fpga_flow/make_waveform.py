"""Generate a small GTKWave-compatible VCD from GHDL simulation.

Research flag only -- never a diagnosis, not a medical device.
Uses the first 5 edge vectors only. This is a simulation artifact, not hardware evidence.
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "fpga_flow")
WORK = os.path.join(OUT, "wave_work")
GHDL = shutil.which("ghdl") or os.environ.get("GHDL_PATH", "ghdl")
RTL = os.path.join(ROOT, "hw", "rtl")
TB = os.path.join(ROOT, "hw", "tb")
RTL_FILES = ["weights_pkg.vhd", "coef_mac.vhd", "controller.vhd", "exp_lut.vhd",
             "scaler_stage.vhd", "sq_dist_mac.vhd", "svc_rbf_infer.vhd", "top_uart.vhd"]


def main():
    os.makedirs(WORK, exist_ok=True)
    src = os.path.join(ROOT, "tb_extra", "vectors", "edge.txt")
    lines = [ln for ln in open(src, encoding="utf-8")
             if ln.strip() and not ln.startswith("#")][:1]
    vec = os.path.join(OUT, "wave_vectors.txt")
    with open(vec, "w", encoding="utf-8") as f:
        f.writelines(lines)
    for fn in RTL_FILES + ["tb_svc_rbf_infer.vhd"]:
        base = RTL if fn in RTL_FILES else TB
        shutil.copy(os.path.join(base, fn), os.path.join(WORK, fn))
    wrapper = os.path.join(WORK, "tb_wave.vhd")
    with open(wrapper, "w", encoding="utf-8") as f:
        f.write("""library ieee;
use ieee.std_logic_1164.all;
entity tb_wave is end entity;
architecture sim of tb_wave is
begin
  uut : entity work.tb_svc_rbf_infer
    generic map (N_LANES_G => 8, N_FEATURES_G => 60, N_SV_G => 60,
      N_VECTORS_G => 1, CLK_NS => 10.0,
      VEC_FILE => "../wave_vectors.txt",
      OUT_FILE => "../wave_out.txt", STATUS_FILE => "../wave_status.txt",
      REPORT_FSM => false, DEBUG_TAPS => false);
end architecture;
""")
    for fn in RTL_FILES + ["tb_svc_rbf_infer.vhd", "tb_wave.vhd"]:
        p = subprocess.run([GHDL, "-a", "--std=08", fn], cwd=WORK, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if p.returncode:
            print("ANALYZE FAIL", fn); print(p.stdout[-2000:]); return 1
    vcd = os.path.join(OUT, "edge_wave.vcd")
    p = subprocess.run([GHDL, "-r", "--std=08", "tb_wave", "--stop-time=200us",
                        "--vcd=" + vcd, "--assert-level=error"], cwd=WORK, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = os.path.join(OUT, "wave_ghdl.log")
    open(log, "w", encoding="utf-8").write(p.stdout)
    sp = os.path.join(OUT, "wave_status.txt")
    status = open(sp, encoding="utf-8").read().strip() if os.path.exists(sp) else "NO_STATUS"
    print("STATUS:", status, "rc:", p.returncode,
          "vcd bytes:", os.path.getsize(vcd) if os.path.exists(vcd) else 0)
    print("LOG:", log)
    return 0 if status.startswith("PASS") and os.path.exists(vcd) else 1


if __name__ == "__main__":
    sys.exit(main())
