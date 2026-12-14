"""Phase 2: GHDL confirmation of the cycle formula for two pruned variants.

Research flag only -- never a diagnosis, not a medical device.
Creates self-contained variant folders under experiments/pruning/ghdl_variants/.
Does not modify hw/rtl or hw/tb.
"""
import json
import math
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "experiments", "pruning", "ghdl_variants")
sys.path.insert(0, os.path.join(ROOT, "experiments", "pruning"))
sys.path.insert(0, os.path.join(ROOT, "software_outputs"))
from study import fixed_decision, mean_all, inv_all, SV_ALL, dual_all, lut, INT_Q, THR_Q  # noqa: E402
from golden_reference import sat as gsat, round_shift as grshift  # noqa: E402

GHDL = shutil.which("ghdl") or os.environ.get("GHDL_PATH", "ghdl")
fmt = json.load(open(os.path.join(ROOT, "hw", "vectors", "formats.json"), encoding="utf-8"))
RTL = os.path.join(ROOT, "hw", "rtl")
TB = os.path.join(ROOT, "hw", "tb")
order = sorted(range(60), key=lambda i: abs(dual_all[i]))


def pkg_text(k, m, mean, inv, dual, sv, intercept_q, threshold_q):
    dims = f"""

  constant MEAN_Q : mean_array_t := (
{', '.join(f'to_signed({v},24)' for v in mean)});
  constant INV_SCALE_Q : inv_array_t := (
{', '.join(f'to_signed({v},24)' for v in inv)});
  constant DUAL_Q : dual_array_t := (
{', '.join(f'to_signed({v},16)' for v in dual)});
  constant SV_Q : sv_array_t := (
{', '.join('(' + ', '.join(f'to_signed({v},16)' for v in row) + ')' for row in sv)});
  constant EXP_LUT_Q : lut_array_t := (
{', '.join(f'to_unsigned({v},17)' for v in lut)});
"""
    head = f"""library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

package weights_pkg is
  constant N_FEATURES : integer := {k};
  constant N_SV       : integer := {m};
  constant RAW_BITS   : integer := 24;
  constant INV_BITS   : integer := 24;
  constant SCALED_BITS: integer := 16;
  constant D2_BITS    : integer := 40;
  constant T_BITS     : integer := 17;
  constant LUT_W      : integer := 17;
  constant LUT_BITS   : integer := 17;
  constant LUT_DEPTH  : integer := 2049;
  constant ACC_BITS   : integer := 48;
  constant SHIFT_SCALED : integer := 15;
  constant GAMMA_MULT : integer := 4546;
  constant SHIFT_T    : integer := 30;
  constant LUT_SHIFT  : integer := 5;
  constant THRESHOLD_Q: integer := {threshold_q};
  constant INTERCEPT_Q: integer := {intercept_q};
  type mean_array_t is array (0 to N_FEATURES-1) of signed(23 downto 0);
  type inv_array_t is array (0 to N_FEATURES-1) of signed(23 downto 0);
  type dual_array_t is array (0 to N_SV-1) of signed(15 downto 0);
  type sv_array_t is array (0 to N_SV-1, 0 to N_FEATURES-1) of signed(15 downto 0);
  type lut_array_t is array (0 to LUT_DEPTH-1) of unsigned(LUT_W-1 downto 0);
"""
    return head + dims + "\nend package weights_pkg;\n"


def refit_offset(subjects, raw_by_id, mean, inv, sv, dual, y, ids):
    vals = [fixed_decision(raw_by_id[s], mean, inv, sv, dual, INT_Q, THR_Q)[0] for s in subjects]
    grid = __import__("numpy").percentile(vals, __import__("numpy").linspace(0, 100, 41))
    best = (-1, 0.0)
    for off in grid:
        b = ( (__import__("numpy").array(vals) + off) > 0).astype(int)
        sc = __import__("sklearn.metrics", fromlist=["balanced_accuracy_score"]).balanced_accuracy_score(y, b)
        if sc > best[0]:
            best = (sc, float(off))
    return INT_Q + int(round(best[1] * 2 ** fmt["acc_frac"]))


def make_variant(name, k, m, mean, inv, dual, sv):
    import pandas as pd
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    S = pd.read_csv(os.path.join(ROOT, "ml_project", "data", "interim", "subject_features.csv"),
                    dtype={"ID": str, "Class": str})
    ids = {n: set(pd.read_csv(os.path.join(ROOT, "ml_project", "data", "splits",
                                          f"{n}_subjects.csv"), dtype=str)["ID"])
           for n in ("train", "validation", "test")}
    tr = S[S.ID.isin(ids["train"] | ids["validation"])].reset_index(drop=True)
    y = (tr.Class == "ADHD").astype(int).to_numpy()
    raw_by_id = {}
    with open(os.path.join(ROOT, "hw", "vectors", "test_vectors.txt"), encoding="utf-8") as f:
        for ln in f:
            if ln.startswith("subj:"):
                p = ln.split(); raw_by_id[p[0].split(":", 1)[1]] = [int(x) for x in p[3:]]
    iq = refit_offset(list(tr.ID), raw_by_id, mean, inv, sv, dual, y, ids)
    with open(os.path.join(d, "weights_pkg.vhd"), "w", encoding="utf-8") as f:
        f.write(pkg_text(k, m, mean, inv, dual, sv, iq, THR_Q))
    for fn in os.listdir(RTL):
        if fn != "weights_pkg.vhd" and fn.endswith(".vhd"):
            shutil.copy(os.path.join(RTL, fn), os.path.join(d, fn))
    tb_src = open(os.path.join(TB, "tb_svc_rbf_infer.vhd"), encoding="utf-8").read()
    old = "generic map (N_LANES => N_LANES_G, DEBUG_TAPS => DEBUG_TAPS)"
    new = ("generic map (N_LANES => N_LANES_G, N_FEATURES => N_FEATURES_G, N_SV_G => N_SV_G, "
           "DEBUG_TAPS => DEBUG_TAPS, INTERCEPT_Q_G => INTERCEPT_Q_G, "
           "THRESHOLD_Q_G => THRESHOLD_Q_G)")
    assert old in tb_src
    tb_src = tb_src.replace(old, new)
    old_gen = ("    DEBUG_TAPS   : boolean := true    -- forward to DUT; false speeds up verification runs\n"
               "  );")
    new_gen = ("    DEBUG_TAPS   : boolean := true;   -- forward to DUT; false speeds up verification runs\n"
               "    INTERCEPT_Q_G : integer := -30735621;\n"
               "    THRESHOLD_Q_G : integer := -814237\n"
               "  );")
    assert old_gen in tb_src
    tb_src = tb_src.replace(old_gen, new_gen)
    with open(os.path.join(d, "tb_svc_rbf_infer.vhd"), "w", encoding="utf-8") as f:
        f.write(tb_src)
    test_ids = [sid for sid in raw_by_id if sid in ids["test"]][:20]
    with open(os.path.join(d, "vectors.txt"), "w", encoding="utf-8") as f:
        f.write("# variant confirmation vectors\n")
        for sid in test_ids:
            q, b = fixed_decision(raw_by_id[sid], mean, inv, sv, dual, iq, THR_Q)
            f.write(f"{int(round(q * 2 ** fmt['acc_frac']))} {b} " +
                    " ".join(str(x) for x in raw_by_id[sid][:k]) + "\n")
    with open(os.path.join(d, "tb_top.vhd"), "w", encoding="utf-8") as f:
        f.write(f"""library ieee;
use ieee.std_logic_1164.all;
entity tb_top is end entity;
architecture sim of tb_top is
begin
  uut : entity work.tb_svc_rbf_infer
    generic map (
      N_LANES_G => 8, N_FEATURES_G => {k}, N_SV_G => {m}, N_VECTORS_G => 20,
      INTERCEPT_Q_G => {iq}, THRESHOLD_Q_G => {THR_Q},
      CLK_NS => 10.0,
      VEC_FILE => "vectors.txt", OUT_FILE => "out.txt", STATUS_FILE => "status.txt",
      REPORT_FSM => false, DEBUG_TAPS => false);
end architecture;
""")
    return d


def run_variant(d):
    files = ["weights_pkg.vhd", "coef_mac.vhd", "controller.vhd", "exp_lut.vhd",
             "scaler_stage.vhd", "sq_dist_mac.vhd", "svc_rbf_infer.vhd", "top_uart.vhd",
             "tb_svc_rbf_infer.vhd", "tb_top.vhd"]
    out = []
    for fn in files:
        r = subprocess.run([GHDL, "-a", "--std=08", fn], cwd=d, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        out.append(r.stdout)
        if r.returncode:
            return r.returncode, "".join(out)
    r = subprocess.run([GHDL, "-r", "--std=08", "tb_top", "--stop-time=20ms",
                        "--assert-level=error"], cwd=d, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out.append(r.stdout)
    txt = "".join(out)
    with open(os.path.join(d, "ghdl_console.txt"), "w", encoding="utf-8") as f:
        f.write(txt)
    return r.returncode, txt


def main():
    os.makedirs(OUT, exist_ok=True)
    keep50 = sorted(order[60 - 50:])  # top 50 by |alpha|
    d1 = make_variant("svdrop50", 60, 50, mean_all, inv_all, [dual_all[i] for i in keep50],
                      [SV_ALL[i] for i in keep50])
    k = 30
    idx = list(range(k))
    mean30 = [mean_all[i] for i in idx]
    inv30 = [inv_all[i] for i in idx]
    sv30 = [[row[i] for i in idx] for row in SV_ALL]
    d2 = make_variant("features30", k, 60, mean30, inv30, dual_all, sv30)
    summary = []
    for d, k, m, name in ((d1, 60, 50, "svdrop50"), (d2, 30, 60, "features30")):
        rc, txt = run_variant(d)
        lat = None
        for line in txt.splitlines():
            if "LATENCY_MEAN=" in line:
                lat = int(line.split("LATENCY_MEAN=")[1].split()[0])
        expected = 1 + k + (k + 1) + m * ((k + 7) // 8 + 2) + 1
        summary.append(dict(variant=name, k=k, m=m, rc=rc, latency_mean=lat,
                            formula_cycles_B=expected,
                            console=os.path.relpath(os.path.join(d, "ghdl_console.txt"), ROOT)))
        print(json.dumps(summary[-1]))
    json.dump(summary, open(os.path.join(ROOT, "experiments", "pruning", "ghdl_confirmation.json"), "w"), indent=2)
    return 0 if all(s["rc"] == 0 and s["latency_mean"] == s["formula_cycles_B"] for s in summary) else 1


if __name__ == "__main__":
    sys.exit(main())
