"""Export local subject features to ignored, golden-labeled hardware vectors.

Run after generating subject_features.csv with ml_project/src/data/build_subject_table.py.
The output contains participant identifiers and must remain local.
"""
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VEC = os.path.join(ROOT, "hw", "vectors")
FEATURES = os.path.join(ROOT, "ml_project", "data", "interim", "subject_features.csv")
FEATURE_NAMES = os.path.join(ROOT, "ml_project", "models", "best_model", "feature_names.json")
OUTPUT = os.path.join(VEC, "test_vectors.txt")
sys.path.insert(0, os.path.join(ROOT, "software_outputs"))
from golden_reference import GoldenSVC  # noqa: E402


def load_mem(name):
    with open(os.path.join(VEC, name), encoding="utf-8") as f:
        return [int(value) for value in f.read().split()]


def main():
    with open(os.path.join(VEC, "formats.json"), encoding="utf-8") as f:
        fmt = json.load(f)
    with open(FEATURE_NAMES, encoding="utf-8") as f:
        selected = json.load(f)["selected_features"]
    mean = load_mem("mean.mem")
    inv = load_mem("inv_scale.mem")
    dual = load_mem("dual.mem")
    lut = load_mem("exp_lut.mem")
    sv_flat = load_mem("sv.mem")
    n_features = int(fmt["n_features"])
    if len(selected) != n_features or len(mean) != n_features or len(inv) != n_features:
        raise ValueError(f"expected {n_features} selected features and scaler values")
    if len(sv_flat) != int(fmt["n_sv"]) * n_features:
        raise ValueError("support-vector memory length does not match formats.json")
    sv = [sv_flat[i * n_features:(i + 1) * n_features]
          for i in range(int(fmt["n_sv"]))]
    golden = GoldenSVC(fmt, mean, inv, sv, dual,
                       fmt["intercept_q"], fmt["threshold_q"], lut)
    limit = 1 << (int(fmt["raw_bits"]) - 1)
    scale = 1 << int(fmt["raw_frac"])
    count = 0

    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(FEATURES, newline="", encoding="utf-8") as source, \
            open(OUTPUT, "w", encoding="utf-8") as target:
        reader = csv.DictReader(source)
        required = {"ID", "Class", *selected}
        missing = required.difference(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{FEATURES} is missing required columns: {sorted(missing)}")
        target.write("# Local participant-derived vectors; do not commit\n")
        for row in reader:
            raw = []
            for name in selected:
                try:
                    value = round(float(row[name]) * scale)
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"invalid feature value in column {name!r}") from exc
                raw.append(max(-limit, min(limit - 1, value)))
            decision_q, decision_bit, _ = golden.infer(raw)
            target.write(f"subj:{row['ID']} {decision_q} {decision_bit} " +
                         " ".join(str(value) for value in raw) + "\n")
            count += 1
    print(f"EXPORTED: vectors={count}; local output={OUTPUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
