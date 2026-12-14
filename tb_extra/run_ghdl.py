"""Run Phase 4 vector sets in GHDL for A and B.
Research flag only -- never a diagnosis, not a medical device.
"""
import csv
import math
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "tb_extra", "ghdl_work")
VSET = os.path.join(ROOT, "tb_extra", "vectors")
GHDL = shutil.which("ghdl") or os.environ.get("GHDL_PATH", "ghdl")
RTL = os.path.join(ROOT, "hw", "rtl")
TB = os.path.join(ROOT, "hw", "tb")
RTL_FILES = ["weights_pkg.vhd", "coef_mac.vhd", "controller.vhd", "exp_lut.vhd",
             "scaler_stage.vhd", "sq_dist_mac.vhd", "svc_rbf_infer.vhd", "top_uart.vhd"]


def prepare():
    os.makedirs(WORK, exist_ok=True)
    for fn in RTL_FILES + ["tb_svc_rbf_infer.vhd"]:
        src = os.path.join(RTL, fn) if fn in RTL_FILES else os.path.join(TB, fn)
        shutil.copy(src, os.path.join(WORK, fn))


def count(path):
    n = 0
    for ln in open(path, encoding="utf-8"):
        s = ln.strip()
        if s and not s.startswith("#"):
            n += 1
    return n


def run(setname, lanes):
    vfile = os.path.join(VSET, setname + ".txt")
    n = count(vfile)
    g = math.ceil(60 / lanes)
    cyc = 3 * 60 + 1 + 60 * (g + 2)
    # Generous simulation budget: the 1.5x estimate was too tight for edge and L1 runs.
    stop = f"{int(n * cyc * 10 * 3 / 1e6) + 5}ms"
    out = f"out_{setname}_L{lanes}.txt"
    status = f"status_{setname}_L{lanes}.txt"
    with open(os.path.join(WORK, "tb_top.vhd"), "w", encoding="utf-8") as f:
        f.write(f"""library ieee;
use ieee.std_logic_1164.all;
entity tb_top is end entity;
architecture sim of tb_top is
begin
  uut : entity work.tb_svc_rbf_infer
    generic map (N_LANES_G => {lanes}, N_FEATURES_G => 60, N_SV_G => 60,
      N_VECTORS_G => {n}, CLK_NS => 10.0,
      VEC_FILE => "../vectors/{setname}.txt", OUT_FILE => "{out}",
      STATUS_FILE => "{status}", REPORT_FSM => false, DEBUG_TAPS => false);
end architecture;
""")
    log = []
    for fn in RTL_FILES + ["tb_svc_rbf_infer.vhd", "tb_top.vhd"]:
        r = subprocess.run([GHDL, "-a", "--std=08", fn], cwd=WORK, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log.append(r.stdout)
        if r.returncode:
            return dict(set=setname, lanes=lanes, status="ANALYZE_FAIL", rc=r.returncode)
    r = subprocess.run([GHDL, "-r", "--std=08", "tb_top", f"--stop-time={stop}",
                        "--assert-level=error"], cwd=WORK, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log.append(r.stdout)
    lp = os.path.join(WORK, f"ghdl_{setname}_L{lanes}.log")
    open(lp, "w", encoding="utf-8").write("".join(log))
    stp = os.path.join(WORK, status)
    st = open(stp, encoding="utf-8").read().strip() if os.path.exists(stp) else "NO_STATUS"
    return dict(set=setname, lanes=lanes, vectors=n, status=st, rc=r.returncode,
                log=os.path.relpath(lp, ROOT), stop=stop)


def main():
    prepare()
    rows = []
    for setname in ("random5000", "sat1000", "edge"):
        for lanes in (8, 1):
            r = run(setname, lanes)
            print(r)
            rows.append(r)
    with open(os.path.join(ROOT, "tb_extra", "verification_summary.csv"),
              "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow(r)
    return 0 if all(str(r.get("status", "")).startswith("PASS") for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
