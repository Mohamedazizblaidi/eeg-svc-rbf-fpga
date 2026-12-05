"""Generate restart vectors and run the restart-mid-sequence GHDL test."""
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hw", "verify"))
sys.path.insert(0, os.path.join(ROOT, "software_outputs"))
from golden_reference import GoldenSVC  # noqa: E402
from rtl_emulator import load_mem  # noqa: E402

GHDL = r"C:\tools\bin\ghdl.exe"
WORK = os.path.join(ROOT, "tb_extra", "restart_work")
RTL = os.path.join(ROOT, "hw", "rtl")
VEC = os.path.join(ROOT, "hw", "vectors")
fmt = json.load(open(os.path.join(VEC, "formats.json"), encoding="utf-8"))
mean = load_mem("mean.mem"); inv = load_mem("inv_scale.mem")
dual = load_mem("dual.mem"); lut = load_mem("exp_lut.mem")
sv_flat = load_mem("sv.mem")
SV = [sv_flat[i * 60:(i + 1) * 60] for i in range(60)]
golden = GoldenSVC(fmt, mean, inv, SV, dual, fmt["intercept_q"], fmt["threshold_q"], lut)


def main():
    ids = set(__import__("pandas").read_csv(
        os.path.join(ROOT, "ml_project", "data", "splits", "train_subjects.csv"), dtype=str)["ID"])
    raws = []
    for ln in open(os.path.join(VEC, "test_vectors.txt"), encoding="utf-8"):
        if ln.startswith("subj:"):
            p = ln.split()
            if p[0].split(":", 1)[1] in ids:
                raws.append([int(x) for x in p[3:]])
    raws = raws[:10]
    with open(os.path.join(WORK, "restart_vectors.txt"), "w", encoding="utf-8") as f:
        for raw in raws:
            q, b, _ = golden.infer(raw)
            f.write(f"{q} {b} " + " ".join(str(x) for x in raw) + "\n")
    files = ["weights_pkg.vhd", "coef_mac.vhd", "controller.vhd", "exp_lut.vhd",
             "scaler_stage.vhd", "sq_dist_mac.vhd", "svc_rbf_infer.vhd", "top_uart.vhd"]
    for fn in files:
        shutil.copy(os.path.join(RTL, fn), os.path.join(WORK, fn))
    log = []
    for fn in files + ["tb_restart.vhd"]:
        r = subprocess.run([GHDL, "-a", "--std=08", fn], cwd=WORK, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log.append(r.stdout)
        if r.returncode:
            print("ANALYZE FAIL", fn); print(r.stdout)
            return 1
    r = subprocess.run([GHDL, "-r", "--std=08", "tb_restart", "--stop-time=30ms",
                        "--assert-level=error"], cwd=WORK, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log.append(r.stdout)
    open(os.path.join(WORK, "restart_ghdl.log"), "w", encoding="utf-8").write("".join(log))
    sp = os.path.join(WORK, "restart_status.txt")
    st = open(sp, encoding="utf-8").read().strip() if os.path.exists(sp) else "NO_STATUS"
    print("RESTART STATUS:", st, "rc=", r.returncode)
    json.dump(dict(status=st, rc=r.returncode, vectors=len(raws),
                   log=os.path.join(WORK, "restart_ghdl.log")),
              open(os.path.join(ROOT, "tb_extra", "restart_summary.json"), "w"), indent=2)
    return 0 if st.startswith("PASS") else 1


if __name__ == "__main__":
    sys.exit(main())
