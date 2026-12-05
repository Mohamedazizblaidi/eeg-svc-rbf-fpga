"""Phase 3: calibration and abstention study.

Research flag only -- never a diagnosis, not a medical device.
Frozen protocol: experiments/calibration/PROTOCOL_FROZEN.md
"""
import json
import math
import os
import sys

import joblib
import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "experiments", "calibration")
fmt = json.load(open(os.path.join(ROOT, "hw", "vectors", "formats.json"), encoding="utf-8"))
THRESH = fmt["threshold_q"] / (2 ** fmt["acc_frac"])
lines = []
def say(s=""):
    print(s); lines.append(str(s))


def ece(y, p, bins):
    y = np.asarray(y); p = np.asarray(p)
    edges = np.linspace(0, 1, bins + 1)
    total = 0.0
    for i in range(bins):
        m = (p >= edges[i]) & (p < edges[i + 1] if i < bins - 1 else p <= edges[i + 1])
        if m.any():
            total += m.mean() * abs(y[m].mean() - p[m].mean())
    return float(total)


def boot_ci(y, p, n=2000, seed=42):
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        ix = rng.integers(0, len(y), len(y))
        if len(np.unique(np.asarray(y)[ix])) < 2:
            continue
        out.append(np.mean((np.asarray(p)[ix] > 0.5).astype(int) == np.asarray(y)[ix]))
    return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))]


def main():
    os.makedirs(OUT, exist_ok=True)
    S = pd.read_csv(os.path.join(ROOT, "ml_project", "data", "interim", "subject_features.csv"),
                    dtype={"ID": str, "Class": str})
    meta = json.load(open(os.path.join(ROOT, "ml_project", "data", "interim",
                                       "subject_feature_metadata.json"), encoding="utf-8"))
    rich = meta["feature_groups"]["rich"]
    ids = {n: set(pd.read_csv(os.path.join(ROOT, "ml_project", "data", "splits",
                                          f"{n}_subjects.csv"), dtype=str)["ID"])
           for n in ("train", "validation", "test")}
    tr = S[S.ID.isin(ids["train"] | ids["validation"])].reset_index(drop=True)
    te = S[S.ID.isin(ids["test"])].reset_index(drop=True)
    ytr = (tr.Class == "ADHD").astype(int).to_numpy()
    yte = (te.Class == "ADHD").astype(int).to_numpy()
    Xtr, Xte = tr[rich].to_numpy(), te[rich].to_numpy()
    groups = tr.ID.to_numpy()
    model = joblib.load(os.path.join(ROOT, "ml_project", "models", "exported",
                                     "subject_feature_pipeline.joblib"))

    # out-of-fold training predictions
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    from sklearn.base import clone
    oof = np.zeros(len(ytr))
    for a, b in cv.split(Xtr, ytr, groups):
        m = clone(model)
        m.fit(Xtr[a], ytr[a])
        oof[b] = m.decision_function(Xtr[b])
    test_dec = model.decision_function(Xte)
    pd.DataFrame(dict(ID=tr.ID, y=ytr, oof_decision=oof)).to_csv(
        os.path.join(OUT, "oof_train_predictions.csv"), index=False)
    pd.DataFrame(dict(ID=te.ID, y=yte, test_decision=test_dec)).to_csv(
        os.path.join(OUT, "test_predictions.csv"), index=False)
    say(f"OOF train subjects={len(ytr)} test subjects={len(yte)} threshold_real={THRESH:.9f}")

    platt = LogisticRegression(C=1e6, solver="lbfgs", max_iter=1000).fit(oof.reshape(-1, 1), ytr)
    iso = IsotonicRegression(out_of_bounds="clip").fit(oof, ytr)
    methods = {
        "uncalibrated_sigmoid": expit(test_dec),
        "platt": platt.predict_proba(test_dec.reshape(-1, 1))[:, 1],
        "isotonic": iso.predict(test_dec),
    }
    rows = []
    for name, p in methods.items():
        row = dict(method=name, brier=float(np.mean((p - yte) ** 2)),
                   ece5=ece(yte, p, 5), ece10=ece(yte, p, 10),
                   ci_acc=boot_ci(yte, p))
        rows.append(row)
        say(f"{name}: Brier={row['brier']:.6f} ECE5={row['ece5']:.6f} "
            f"ECE10={row['ece10']:.6f} acc_CI={row['ci_acc']}")
    with open(os.path.join(OUT, "calibration_metrics.csv"), "w", newline="", encoding="utf-8") as f:
        import csv
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow(r)

    # reliability diagrams
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    for ax, (name, p) in zip(axes, methods.items()):
        edges = np.linspace(0, 1, 6)
        xs, ys = [], []
        for i in range(5):
            m = (p >= edges[i]) & (p <= edges[i + 1])
            if m.any():
                xs.append(float(p[m].mean())); ys.append(float(yte[m].mean()))
        ax.plot([0, 1], [0, 1], "--", color="grey")
        ax.scatter(xs, ys)
        ax.set_xlim(0, 1); ax.set_ylim(0, 1)
        ax.set_title(name + f"\nECE5={ece(yte, p, 5):.3f}")
        ax.set_xlabel("Mean predicted probability"); ax.set_ylabel("Observed fraction")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "reliability.png"), dpi=160)
    plt.close(fig)

    # abstention margin chosen on OOF training only
    target = 0.80
    margins = np.linspace(0, 4, 4001)
    dist = np.abs(oof - THRESH)
    qualifying = [float(m) for m in margins if (dist >= m).mean() >= target]
    chosen = max(qualifying)
    cover_oof = float((dist >= chosen).mean())
    mq = int(round(chosen * 2 ** fmt["acc_frac"]))
    say(f"ABSTENTION target_coverage={target} chosen_margin_real={chosen:.6f} "
        f"margin_q={mq} oof_coverage={cover_oof:.6f}")

    tdist = np.abs(test_dec - THRESH)
    keep = tdist >= chosen
    cover_test = float(keep.mean())
    abstain_rate = float(1 - keep.mean())
    acc_keep = float(np.mean((test_dec[keep] > THRESH).astype(int) == yte[keep]))
    ci_keep = boot_ci(yte[keep], test_dec[keep])
    say(f"TEST coverage={cover_test:.6f} abstention_rate={abstain_rate:.6f} "
        f"accuracy_on_kept={acc_keep:.6f} CI={ci_keep}")

    json.dump(dict(threshold_real=THRESH, target_coverage=target, chosen_margin_real=chosen,
                   margin_q=mq, oof_coverage=cover_oof, test_coverage=cover_test,
                   abstention_rate=abstain_rate, accuracy_on_kept=acc_keep,
                   accuracy_kept_ci=ci_keep,
                   calibration=rows),
              open(os.path.join(OUT, "summary.json"), "w"), indent=2)
    with open(os.path.join(OUT, "paper_text.md"), "w", encoding="utf-8") as f:
        f.write("Calibration on 19 test subjects is weak: bootstrap intervals are wide and "
                "every figure here must be read as illustrative only.\n\n")
        f.write("| Method | Brier | ECE-5 | ECE-10 |\n|---|---:|---:|---:|\n")
        for r in rows:
            f.write(f"| {r['method']} | {r['brier']:.4f} | {r['ece5']:.4f} | {r['ece10']:.4f} |\n")
        f.write(f"\nAbstention margin chosen on out-of-fold training predictions for {target:.0%} "
                f"coverage: {chosen:.4f} real units, integer {mq} in Q8.24. Test coverage "
                f"{cover_test:.3f}, abstention rate {abstain_rate:.3f}, accuracy on kept subjects "
                f"{acc_keep:.3f} with 95% CI [{ci_keep[0]:.3f}, {ci_keep[1]:.3f}]. "
                "In hardware this is one absolute-difference comparator against the margin "
                "in addition to the existing threshold comparator. No VHDL was changed.\n")
    say("OUTPUTS: " + OUT)
    with open(os.path.join(OUT, "summary.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
