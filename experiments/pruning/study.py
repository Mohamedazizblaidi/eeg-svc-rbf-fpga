"""Phase 2: support-vector and feature pruning study.

Research flag only -- never a diagnosis, not a medical device.
Frozen protocol: experiments/pruning/PROTOCOL_FROZEN.md
All numbers are written by this script to experiments/pruning/.
"""
import csv
import json
import math
import os
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.metrics import balanced_accuracy_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import NuSVC, SVC

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "experiments", "pruning")
sys.path.insert(0, os.path.join(ROOT, "software_outputs"))
from golden_reference import GoldenSVC  # noqa: E402

VEC = os.path.join(ROOT, "hw", "vectors")
fmt = json.load(open(os.path.join(VEC, "formats.json"), encoding="utf-8"))
mean_all = [int(x) for x in open(os.path.join(VEC, "mean.mem"), encoding="utf-8").read().split()]
inv_all = [int(x) for x in open(os.path.join(VEC, "inv_scale.mem"), encoding="utf-8").read().split()]
dual_all = [int(x) for x in open(os.path.join(VEC, "dual.mem"), encoding="utf-8").read().split()]
lut = [int(x) for x in open(os.path.join(VEC, "exp_lut.mem"), encoding="utf-8").read().split()]
sv_flat = [int(x) for x in open(os.path.join(VEC, "sv.mem"), encoding="utf-8").read().split()]
SV_ALL = [sv_flat[i * 60:(i + 1) * 60] for i in range(60)]
INT_Q = fmt["intercept_q"]
THR_Q = fmt["threshold_q"]

lines = []
def say(s=""):
    print(s)
    lines.append(str(s))


def load_data():
    S = pd.read_csv(os.path.join(ROOT, "ml_project", "data", "interim", "subject_features.csv"),
                    dtype={"ID": str, "Class": str})
    meta = json.load(open(os.path.join(ROOT, "ml_project", "data", "interim",
                                       "subject_feature_metadata.json"), encoding="utf-8"))
    ids = {n: set(pd.read_csv(os.path.join(ROOT, "ml_project", "data", "splits",
                                          f"{n}_subjects.csv"), dtype=str)["ID"])
           for n in ("train", "validation", "test")}
    rich = meta["feature_groups"]["rich"]
    subjvec = {}
    with open(os.path.join(VEC, "test_vectors.txt"), encoding="utf-8") as f:
        for ln in f:
            s = ln.strip()
            if s.startswith("subj:"):
                p = s.split()
                subjvec[p[0].split(":", 1)[1]] = [int(x) for x in p[3:]]
    return S, rich, ids, subjvec


def make_pipe(kind="svc", k=60, nu=None):
    model = (SVC(kernel="rbf", C=31.43, gamma=0.004335, probability=True, random_state=42)
             if kind == "svc" else
             NuSVC(kernel="rbf", nu=nu, gamma=0.004335, probability=True, random_state=42))
    return Pipeline([("scale", StandardScaler()),
                     ("select", SelectKBest(f_classif, k=k)),
                     ("model", model)])


def cv_oof(pipe_factory, X, y, groups):
    oof = np.zeros(len(y))
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    for tr, te in cv.split(X, y, groups):
        m = pipe_factory()
        m.fit(X[tr], y[tr])
        oof[te] = m.decision_function(X[te])
    return oof


def fixed_decision(raw_q, mean, inv, sv, dual, intercept_q, threshold_q):
    """Deployed fixed-point arithmetic with variable SV/feature counts.

    The protected golden_reference.py hardcodes 60; this local copy uses the
    same operations and constants but loops over len(sv) and len(sv[0]).
    """
    from golden_reference import sat as gsat, round_shift as grshift
    sh_scaled = fmt["shift_scaled"]
    scaled = []
    for j in range(len(sv[0])):
        scaled.append(gsat(((int(raw_q[j]) - mean[j]) * inv[j]) >> sh_scaled,
                           fmt["scaled_bits"]))
    acc = 0
    for i in range(len(sv)):
        s2 = 0
        for j in range(len(sv[0])):
            d = scaled[j] - sv[i][j]
            s2 += d * d
        s2 = gsat(s2, fmt["d2_bits"])
        tq = gsat((fmt["gamma_mult"] * s2) >> fmt["shift_t"], fmt["t_bits"])
        tq = max(0, min(fmt["lut_max_index_q"], tq))
        idx = tq >> fmt["lut_shift"]
        frac = tq & fmt["lut_mask"]
        l0 = lut[idx]; l1 = lut[min(idx + 1, len(lut) - 1)]
        kq = l0 + grshift((l1 - l0) * frac, fmt["lut_shift"])
        kq = max(0, min(fmt["kernel_one"], kq))
        acc += dual[i] * kq
    total = acc + intercept_q
    dq = gsat(total, fmt["acc_bits"])
    return dq / (2 ** fmt["acc_frac"]), (1 if dq > threshold_q else 0)


def svdrop_oof(raw_by_id, y, ids_order, groups, keep_idx, base_intercept_q, base_threshold_q):
    mean = mean_all; inv = inv_all
    sv = [SV_ALL[i] for i in keep_idx]
    dual = [dual_all[i] for i in keep_idx]
    oof = np.zeros(len(y))
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    for tr, te in cv.split(np.zeros((len(y), 1)), y, groups):
        vals_tr = [fixed_decision(raw_by_id[ids_order[i]], mean, inv, sv, dual,
                                  base_intercept_q, base_threshold_q)[0] for i in tr]
        grid = np.percentile(vals_tr, np.linspace(0, 100, 41))
        best = (-1, 0.0)
        for off in grid:
            b = (np.asarray(vals_tr) + off > 0).astype(int)
            score = balanced_accuracy_score(y[tr], b)
            if score > best[0]:
                best = (score, float(off))
        off_q = int(round(best[1] * 2 ** fmt["acc_frac"]))
        iq = base_intercept_q + off_q
        for i in te:
            oof[i] = fixed_decision(raw_by_id[ids_order[i]], mean, inv, sv, dual,
                                    iq, base_threshold_q)[0]
    return oof


def boot_ci(y, p, n=2000, seed=42):
    rng = np.random.default_rng(seed)
    a, b = [], []
    for _ in range(n):
        ix = rng.integers(0, len(y), len(y))
        if len(np.unique(np.asarray(y)[ix])) < 2:
            continue
        a.append(roc_auc_score(np.asarray(y)[ix], np.asarray(p)[ix]))
        b.append(balanced_accuracy_score(np.asarray(y)[ix], np.asarray(p)[ix] > 0))
    return ([float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))],
            [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))])


def bytes_for(m, k, depth=2049):
    return (m * k * 2 + m * 2 + k * 3 + k * 3 + depth * 2 + 8 + 8)


def cycles_for(m, k, lanes):
    G = math.ceil(k / lanes)
    return 1 + k + (k + 1) + m * (G + 2) + 1


def main():
    os.makedirs(OUT, exist_ok=True)
    S, rich, ids, subjvec = load_data()
    tr = S[S.ID.isin(ids["train"] | ids["validation"])].reset_index(drop=True)
    te = S[S.ID.isin(ids["test"])].reset_index(drop=True)
    ytr = (tr["Class"] == "ADHD").astype(int).to_numpy()
    yte = (te["Class"] == "ADHD").astype(int).to_numpy()
    gtr = tr["ID"].to_numpy()
    Xtr = tr[rich].to_numpy(); Xte = te[rich].to_numpy()

    deployed_bytes = bytes_for(60, 60)
    say(f"DEPLOYED PARAM BYTES recomputed={deployed_bytes} "
        f"(export report value=12051)")
    say(f"TRAINVAL n={len(ytr)} TEST n={len(yte)}")

    # deployed CV baseline
    base_oof = cv_oof(lambda: make_pipe("svc", 60), Xtr, ytr, gtr)
    auc_base = roc_auc_score(ytr, base_oof)
    bacc_base = balanced_accuracy_score(ytr, base_oof > 0)
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    fold_a, fold_b = [], []
    for a, b in cv.split(Xtr, ytr, gtr):
        fold_a.append(roc_auc_score(ytr[b], base_oof[b]))
        fold_b.append(balanced_accuracy_score(ytr[b], base_oof[b] > 0))
    se_auc = float(np.std(fold_a, ddof=1) / math.sqrt(5))
    se_bacc = float(np.std(fold_b, ddof=1) / math.sqrt(5))
    say(f"DEPLOYED CV: AUC={auc_base:.6f} BAcc={bacc_base:.6f} "
        f"SE_AUC={se_auc:.6f} SE_BACC={se_bacc:.6f}")
    say(f"RULE: unacceptable if CV AUC < {auc_base - se_auc:.6f} "
        f"or CV BAcc < {bacc_base - se_bacc:.6f}")

    raw_by_id = {sid: subjvec[sid] for sid in S.ID}
    ids_order = list(tr.ID)
    results = []

    def add(name, method, m, k, oof, X_for_fit=lambda: None):
        auc = roc_auc_score(ytr, oof)
        bacc = balanced_accuracy_score(ytr, oof > 0)
        ok = (auc >= auc_base - se_auc) and (bacc >= bacc_base - se_bacc)
        bts = bytes_for(m, k)
        results.append(dict(variant=name, method=method, n_sv=m, n_features=k,
                            param_bytes=bts, reduction_pct=100 * (1 - bts / deployed_bytes),
                            cv_auc=auc, cv_bacc=bacc, passes_rule=int(ok),
                            meets_70pct=int(ok and bts <= 0.30 * deployed_bytes),
                            cycles_A=cycles_for(m, k, 1), cycles_B=cycles_for(m, k, 8)))

    add("deployed", "baseline", 60, 60, base_oof)

    # (a) refit with reduced support-vector budget via NuSVC, nu chosen on trainval
    for m in (50, 40, 30, 20, 15):
        best_nu, best_diff = None, 10**9
        for nu in np.linspace(0.003, 0.9, 60):
            p = make_pipe("nusvc", 60, float(nu))
            p.fit(Xtr, ytr)
            got = int(np.sum(p.named_steps["model"].n_support_))
            if abs(got - m) < best_diff:
                best_diff, best_nu, best_m = abs(got - m), float(nu), got
        oof = cv_oof(lambda: make_pipe("nusvc", 60, best_nu), Xtr, ytr, gtr)
        add(f"nusvc_budget_{m}", "refit_NuSVC", best_m, 60, oof)
        say(f"NuSVC target={m} chosen_nu={best_nu:.4f} achieved_SV={best_m}")

    # (b) drop lowest |alpha| from exported model, refit offset on training data only
    order = sorted(range(60), key=lambda i: abs(dual_all[i]))
    for m in (50, 40, 30, 20, 15):
        keep = sorted(order[60 - m:])
        oof = svdrop_oof(raw_by_id, ytr, ids_order, gtr, keep, INT_Q, THR_Q)
        add(f"svdrop_{m}", "drop_low_alpha", m, 60, oof)

    # feature pruning, selector inside CV
    for k in (40, 30, 20, 10):
        oof = cv_oof(lambda kk=k: make_pipe("svc", kk), Xtr, ytr, gtr)
        add(f"features_{k}", "selectk", 60, k, oof)

    with open(os.path.join(OUT, "cv_results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        for r in results:
            w.writerow(r)

    # rule frozen; now test evaluated once for every variant, no further selection
    eligible = [r for r in results if r["passes_rule"] and r["variant"] != "deployed"]
    say(f"ELIGIBLE VARIANTS after frozen rule: {len(eligible)}")
    say("ELIGIBLE: " + ",".join(r["variant"] for r in eligible))

    # test predictions: deployed and eligible variants
    test_preds = {}
    dq = np.array([fixed_decision(subjvec[sid], mean_all, inv_all, SV_ALL, dual_all,
                                  INT_Q, THR_Q)[0] for sid in te.ID])
    test_preds["deployed"] = dq
    for r in eligible:
        name = r["variant"]
        if name.startswith("svdrop_"):
            m = r["n_sv"]
            keep = sorted(order[60 - m:])
            sv = [SV_ALL[i] for i in keep]; du = [dual_all[i] for i in keep]
            # offset refit on all trainval, same grid rule
            vals = [fixed_decision(raw_by_id[s], mean_all, inv_all, sv, du, INT_Q, THR_Q)[0]
                    for s in tr.ID]
            grid = np.percentile(vals, np.linspace(0, 100, 41))
            best = (-1, 0.0)
            for off in grid:
                b = (np.asarray(vals) + off > 0).astype(int)
                sc = balanced_accuracy_score(ytr, b)
                if sc > best[0]:
                    best = (sc, float(off))
            iq = INT_Q + int(round(best[1] * 2 ** fmt["acc_frac"]))
            test_preds[name] = np.array([fixed_decision(subjvec[s], mean_all, inv_all, sv, du,
                                                       iq, THR_Q)[0] for s in te.ID])
        elif name.startswith("features_"):
            k = r["n_features"]
            p = make_pipe("svc", k); p.fit(Xtr, ytr)
            test_preds[name] = p.decision_function(Xte)
        elif name.startswith("nusvc_budget_"):
            target = int(name.split("_")[-1])
            # recover nu by repeating the trainval-only search (no test information)
            best_nu, best_diff = None, 10**9
            for nu in np.linspace(0.003, 0.9, 60):
                p = make_pipe("nusvc", 60, float(nu)); p.fit(Xtr, ytr)
                got = int(np.sum(p.named_steps["model"].n_support_))
                if abs(got - target) < best_diff:
                    best_diff, best_nu = abs(got - target), float(nu)
            p = make_pipe("nusvc", 60, best_nu); p.fit(Xtr, ytr)
            test_preds[name] = p.decision_function(Xte)

    rows = []
    for name, pred in test_preds.items():
        r = next(x for x in results if x["variant"] == name)
        ci_a, ci_b = boot_ci(yte, pred)
        rows.append(dict(variant=name, method=r["method"], n_sv=r["n_sv"],
                         n_features=r["n_features"], param_bytes=r["param_bytes"],
                         reduction_pct=r["reduction_pct"], cv_auc=r["cv_auc"],
                         cv_bacc=r["cv_bacc"], passes_rule=r["passes_rule"],
                         meets_70pct=r["meets_70pct"], cycles_A=r["cycles_A"],
                         cycles_B=r["cycles_B"], test_auc=roc_auc_score(yte, pred),
                         test_auc_ci_lo=ci_a[0], test_auc_ci_hi=ci_a[1],
                         test_bacc=balanced_accuracy_score(yte, pred > 0),
                         test_bacc_ci_lo=ci_b[0], test_bacc_ci_hi=ci_b[1]))
    with open(os.path.join(OUT, "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow(r)
    json.dump(dict(deployed_bytes=deployed_bytes, se_auc=se_auc, se_bacc=se_bacc,
                   n_eligible=len(eligible)), open(os.path.join(OUT, "summary.json"), "w"), indent=2)

    # plots
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 5))
    for r in rows:
        ax.scatter(r["cycles_B"], r["cv_auc"], s=40)
        ax.annotate(r["variant"], (r["cycles_B"], r["cv_auc"]), fontsize=7)
    ax.set_xlabel("Cycles per vector, Architecture B"); ax.set_ylabel("Grouped-CV AUC")
    ax.set_title("Pruning Pareto (train+validation choices only)"); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "pareto.png"), dpi=160); plt.close(fig)

    with open(os.path.join(OUT, "paper_table.md"), "w", encoding="utf-8") as f:
        f.write("| Variant | SV | Feat | Bytes | Reduction % | CV AUC | CV BAcc | Test AUC [95% CI] | Test BAcc [95% CI] | Cycles A | Cycles B | Passes rule |\n")
        f.write("|---|---:|---:|---:|---:|---:|---:|---|---|---:|---:|---|\n")
        for r in rows:
            f.write(f"| {r['variant']} | {r['n_sv']} | {r['n_features']} | {r['param_bytes']} | "
                    f"{r['reduction_pct']:.1f} | {r['cv_auc']:.4f} | {r['cv_bacc']:.4f} | "
                    f"{r['test_auc']:.4f} [{r['test_auc_ci_lo']:.3f}, {r['test_auc_ci_hi']:.3f}] | "
                    f"{r['test_bacc']:.4f} [{r['test_bacc_ci_lo']:.3f}, {r['test_bacc_ci_hi']:.3f}] | "
                    f"{r['cycles_A']} | {r['cycles_B']} | {r['passes_rule']} |\n")
    say("RESULTS: " + os.path.join(OUT, "results.csv"))
    with open(os.path.join(OUT, "summary.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
