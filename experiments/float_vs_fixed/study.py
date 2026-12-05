"""Phase 1: float vs fixed-point fidelity study.

Research flag only -- never a diagnosis, not a medical device.
Frozen protocol: experiments/float_vs_fixed/PROTOCOL_FROZEN.md

Outputs (all numbers written by this script):
  experiments/float_vs_fixed/results.csv
  experiments/float_vs_fixed/summary.txt
  experiments/float_vs_fixed/results.json
  experiments/float_vs_fixed/pareto.png
  experiments/float_vs_fixed/paper_table.md
"""
import csv
import itertools
import json
import math
import os
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import balanced_accuracy_score, roc_auc_score

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "experiments", "float_vs_fixed")
sys.path.insert(0, os.path.join(ROOT, "software_outputs"))
from golden_reference import GoldenSVC, sat, round_shift  # noqa: E402

VEC = os.path.join(ROOT, "hw", "vectors")
fmt = json.load(open(os.path.join(VEC, "formats.json"), encoding="utf-8"))
mean = [int(v) for v in open(os.path.join(VEC, "mean.mem"), encoding="utf-8").read().split()]
inv = [int(v) for v in open(os.path.join(VEC, "inv_scale.mem"), encoding="utf-8").read().split()]
dual = [int(v) for v in open(os.path.join(VEC, "dual.mem"), encoding="utf-8").read().split()]
lut = [int(v) for v in open(os.path.join(VEC, "exp_lut.mem"), encoding="utf-8").read().split()]
sv_flat = [int(v) for v in open(os.path.join(VEC, "sv.mem"), encoding="utf-8").read().split()]
sv = [sv_flat[i * 60:(i + 1) * 60] for i in range(60)]
golden = GoldenSVC(fmt, mean, inv, sv, dual,
                   fmt["intercept_q"], fmt["threshold_q"], lut)

lines = []
def say(s=""):
    print(s)
    lines.append(str(s))


def load_subject_vectors():
    out = {}
    with open(os.path.join(VEC, "test_vectors.txt"), encoding="utf-8") as f:
        for ln in f:
            s = ln.strip()
            if not s or s.startswith("#"):
                continue
            p = s.split()
            if p[0].startswith("subj:"):
                out[p[0].split(":", 1)[1]] = [int(x) for x in p[3:]]
    return out


def bootstrap_ci(y, p, n=2000, seed=42):
    rng = np.random.default_rng(seed)
    aucs, baccs = [], []
    for _ in range(n):
        ix = rng.integers(0, len(y), len(y))
        if len(np.unique(np.asarray(y)[ix])) < 2:
            continue
        aucs.append(roc_auc_score(np.asarray(y)[ix], np.asarray(p)[ix]))
        baccs.append(balanced_accuracy_score(np.asarray(y)[ix], np.asarray(p)[ix] > 0))
    return ([float(np.percentile(aucs, 2.5)), float(np.percentile(aucs, 97.5))],
            [float(np.percentile(baccs, 2.5)), float(np.percentile(baccs, 97.5))])


def make_lut(depth):
    shift = 16 - int(round(math.log2(depth - 1)))
    return [int(round(65536.0 * math.exp(-i / 128.0))) for i in range(depth)], shift


def wrap(x, bits):
    m = 1 << bits
    x &= m - 1
    return x - m if x >= (1 << (bits - 1)) else x


BASE = dict(feat_frac=11, sv_frac=11, dual_frac=8, d2_bits=40,
            t_bits=17, kernel_bits=17, acc_bits=48, lut_depth=2049)


def infer_param(raw, cfg, table_lut=None):
    sat_events = 0
    scaled = []
    dfeat = 11 - cfg["feat_frac"]
    for j in range(60):
        sh = ((raw[j] - mean[j]) * inv[j]) >> 15
        s = sat(sh, 16)
        if s != sh:
            sat_events += 1
        if dfeat > 0:
            s = (s >> dfeat) << dfeat
        scaled.append(s)
    dsv = 11 - cfg["sv_frac"]
    svq = [[(v >> dsv) << dsv if dsv > 0 else v for v in row] for row in sv]
    if table_lut is None:
        tbl, lshift = lut, 5
    else:
        tbl, lshift = table_lut
    ddual = 8 - cfg["dual_frac"]
    acc = 0
    for i in range(60):
        s2 = 0
        for j in range(60):
            d = sat(scaled[j] - svq[i][j], 17)
            s2 += d * d
        s2c = sat(s2, cfg["d2_bits"])
        if s2c != s2:
            sat_events += 1
        t = sat((fmt["gamma_mult"] * s2c) >> 30, cfg["t_bits"])
        if t != (fmt["gamma_mult"] * s2c) >> 30:
            sat_events += 1
        tc = max(0, min(fmt["lut_max_index_q"], t))
        if tc != t:
            sat_events += 1
        idx = tc >> lshift
        frac = tc & ((1 << lshift) - 1)
        l0 = tbl[idx]
        l1 = tbl[min(idx + 1, len(tbl) - 1)]
        if frac == 0:
            rv = l0
        else:
            sh = round_shift((l1 - l0) * frac, lshift)
            rv = l0 + sh
        dk = 17 - cfg["kernel_bits"]
        if dk > 0:
            rv = (rv >> dk) << dk
        k = max(0, min(fmt["kernel_one"], rv))
        if k != rv:
            sat_events += 1
        dv = dual[i]
        if ddual > 0:
            dv = (dv >> ddual) << ddual
        p = dv * k
        a2 = wrap(acc + p, cfg["acc_bits"])
        if a2 != acc + p:
            sat_events += 1
        acc = a2
    total = wrap(acc + fmt["intercept_q"], cfg["acc_bits"])
    dq = sat(total, cfg["acc_bits"])
    bit = 1 if dq > fmt["threshold_q"] else 0
    return dq, bit, sat_events


def size_proxy(cfg):
    # bytes of the parameter storage implied by the configuration
    sv_b = cfg["sv_frac"] + 5          # sign + integer bits
    dual_b = cfg["dual_frac"] + 8
    lut_b = cfg["kernel_bits"]
    return (60 * 60 * sv_b + 60 * dual_b + cfg["lut_depth"] * lut_b) / 8.0


def main():
    os.makedirs(OUT, exist_ok=True)
    subjvec = load_subject_vectors()
    S = pd.read_csv(os.path.join(ROOT, "ml_project", "data", "interim", "subject_features.csv"),
                    dtype={"ID": str, "Class": str})
    meta = json.load(open(os.path.join(ROOT, "ml_project", "data", "interim",
                                       "subject_feature_metadata.json"), encoding="utf-8"))
    rich = meta["feature_groups"]["rich"]
    ids = {n: set(pd.read_csv(os.path.join(ROOT, "ml_project", "data", "splits",
                                          f"{n}_subjects.csv"), dtype=str)["ID"])
           for n in ("train", "validation", "test")}
    model = joblib.load(os.path.join(ROOT, "ml_project", "models", "exported",
                                     "subject_feature_pipeline.joblib"))
    X = S[rich].to_numpy()
    fdec = model.decision_function(X)
    y = (S["Class"] == "ADHD").astype(int).to_numpy()

    rows = []
    for idx, sid in enumerate(S["ID"]):
        gq, gbit, _ = golden.infer(subjvec[sid])
        rows.append(dict(ID=sid, group=("test" if sid in ids["test"] else "trainval"),
                         y=int(y[idx]), float_dec=float(fdec[idx]),
                         fixed_q=gq, fixed_dec=gq / (2 ** fmt["acc_frac"]),
                         float_bit=int(fdec[idx] > 0), fixed_bit=gbit))
    D = pd.DataFrame(rows)
    D.to_csv(os.path.join(OUT, "subject_decisions.csv"), index=False)

    # deployed configuration must reproduce golden exactly
    mism = 0
    for _, r in D.iterrows():
        q, b, _ = infer_param(subjvec[r["ID"]], BASE)
        if q != int(r["fixed_q"]) or b != int(r["fixed_bit"]):
            mism += 1
    say(f"DEPLOYED-CONFIG CHECK: subjects={len(D)} mismatches_vs_golden={mism}")
    if mism:
        say("STOP: deployed configuration disagrees with golden; sweep not trusted")
        with open(os.path.join(OUT, "summary.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return 1

    gen2049, sh2049 = make_lut(2049)
    lut_match = sum(1 for a, b in zip(gen2049, lut) if a != b)
    say(f"GENERATED LUT depth=2049 mismatches_vs_exported={lut_match} shift={sh2049}")

    # float vs fixed fidelity
    say("")
    say("FLOAT VS FIXED (decision values in real units, fixed = q / 2**24)")
    for grp in ("trainval", "test"):
        sub = D[D.group == grp]
        err = np.abs(sub.fixed_dec.to_numpy() - sub.float_dec.to_numpy())
        agree = int((sub.float_bit.to_numpy() == sub.fixed_bit.to_numpy()).sum())
        say(f"  {grp}: n={len(sub)} agreement={agree}/{len(sub)} "
            f"mean_abs_error={err.mean():.9f} max_abs_error={err.max():.9f}")

    # test metrics, computed once, after protocol freeze
    te = D[D.group == "test"]
    auc_f = roc_auc_score(te.y, te.float_dec)
    bacc_f = balanced_accuracy_score(te.y, te.float_bit)
    auc_x = roc_auc_score(te.y, te.fixed_dec)
    bacc_x = balanced_accuracy_score(te.y, te.fixed_bit)
    ci_f_auc, ci_f_bacc = bootstrap_ci(te.y.to_numpy(), te.float_dec.to_numpy())
    ci_x_auc, ci_x_bacc = bootstrap_ci(te.y.to_numpy(), te.fixed_dec.to_numpy())
    say(f"  TEST float: AUC={auc_f:.6f} CI={ci_f_auc} BAcc={bacc_f:.6f} CI={ci_f_bacc}")
    say(f"  TEST fixed: AUC={auc_x:.6f} CI={ci_x_auc} BAcc={bacc_x:.6f} CI={ci_x_bacc}")

    # sweeps: trainval only
    train = D[D.group == "trainval"]
    ytr = train.y.to_numpy()
    svectors = {r["ID"]: subjvec[r["ID"]] for _, r in train.iterrows()}
    result_rows = []

    def record(name, cfg, table=None):
        got, sats = [], 0
        for sid, raw in svectors.items():
            q, b, s = infer_param(raw, cfg, table)
            got.append((q / (2 ** cfg["acc_bits"]), b))
            sats += s
        pred = np.array([g[0] for g in got])
        bits = np.array([g[1] for g in got])
        fb = train.float_bit.to_numpy()
        agree = int((bits == fb).sum())
        record_rows = dict(config=name, **cfg,
                           size_bytes=size_proxy(cfg),
                           agreement_trainval=agree, n_trainval=len(train),
                           auc_trainval=roc_auc_score(ytr, pred),
                           bacc_trainval=balanced_accuracy_score(ytr, bits),
                           saturation_events=sats)
        result_rows.append(record_rows)

    record("deployed", BASE)
    axes = {
        "feat_frac": [11, 10, 9, 8, 7, 6, 5, 4],
        "sv_frac": [11, 10, 9, 8, 7, 6, 5, 4],
        "dual_frac": [8, 7, 6, 5, 4, 3, 2],
        "d2_bits": [40, 36, 32, 28, 24, 20, 16],
        "t_bits": [17, 16, 14, 12, 10, 8],
        "kernel_bits": [17, 16, 14, 12, 10, 8],
        "acc_bits": [48, 40, 36, 32, 28, 24],
    }
    for key, vals in axes.items():
        for v in vals:
            cfg = dict(BASE); cfg[key] = v
            record(f"{key}={v}", cfg)
    for depth in (2049, 1024, 512, 256):
        tbl = (lut, 5) if depth == 2049 else make_lut(depth)
        cfg = dict(BASE); cfg["lut_depth"] = depth
        record(f"lut_depth={depth}", cfg, tbl)

    for ffr, dfr, d2b, ab in itertools.product([11, 9, 7], [8, 6, 4], [40, 32], [48, 32]):
        cfg = dict(BASE)
        cfg.update(feat_frac=ffr, sv_frac=ffr, dual_frac=dfr, d2_bits=d2b, acc_bits=ab)
        record(f"joint_f{ffr}_d{dfr}_s{d2b}_a{ab}", cfg)

    with open(os.path.join(OUT, "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(result_rows[0].keys()))
        w.writeheader()
        for r in result_rows:
            w.writerow(r)
    json.dump(dict(metrics=dict(float_auc=auc_f, float_bacc=bacc_f,
                               fixed_auc=auc_x, fixed_bacc=bacc_x,
                               ci_float_auc=ci_f_auc, ci_fixed_auc=ci_x_auc,
                               ci_float_bacc=ci_f_bacc, ci_fixed_bacc=ci_x_bacc),
                   n_configs=len(result_rows)),
              open(os.path.join(OUT, "results.json"), "w"), indent=2)

    # Pareto plot: size proxy vs trainval balanced accuracy
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 5))
    sizes = [r["size_bytes"] for r in result_rows]
    baccs = [r["bacc_trainval"] for r in result_rows]
    ax.scatter(sizes, baccs, s=12, alpha=0.6)
    ax.set_xlabel("Parameter storage proxy (bytes)")
    ax.set_ylabel("Balanced accuracy on 102 train+validation subjects")
    ax.set_title("Float-vs-fixed sweep (no test subjects used for selection)")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "pareto.png"), dpi=160)
    plt.close(fig)

    top = sorted(result_rows, key=lambda r: (-r["bacc_trainval"], r["size_bytes"]))[:10]
    with open(os.path.join(OUT, "paper_table.md"), "w", encoding="utf-8") as f:
        f.write("| Config | Storage proxy (bytes) | Agreement (train+val) | AUC (train+val) | BAcc (train+val) | Saturation events |\n")
        f.write("|---|---:|---:|---:|---:|---:|\n")
        for r in top:
            f.write(f"| {r['config']} | {r['size_bytes']:.1f} | {r['agreement_trainval']}/{r['n_trainval']} | "
                    f"{r['auc_trainval']:.4f} | {r['bacc_trainval']:.4f} | {r['saturation_events']} |\n")

    say("")
    say(f"CONFIGS EVALUATED (train+validation only): {len(result_rows)}")
    say(f"RESULTS: {os.path.join(OUT, 'results.csv')}")
    say(f"PAPER TABLE: {os.path.join(OUT, 'paper_table.md')}")
    with open(os.path.join(OUT, "summary.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
