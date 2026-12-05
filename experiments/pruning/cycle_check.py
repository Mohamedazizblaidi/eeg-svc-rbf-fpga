"""Derive and record the cycle formula confirmed by the two GHDL variant runs.
Research flag only -- never a diagnosis, not a medical device.
"""
import csv
import json
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "experiments", "pruning")
conf = json.load(open(os.path.join(OUT, "ghdl_confirmation.json"), encoding="utf-8"))
rows = []
for c in conf:
    k, m, measured = c["k"], c["m"], c["latency_mean"]
    G = math.ceil(k / 8)
    simple = 1 + k + (k + 1) + m * (G + 2) + 1
    corrected = 3 * k + 1 + m * (G + 2)
    rows.append(dict(variant=c["variant"], k=k, m=m, lanes=8,
                     simple_formula=simple, measured=measured,
                     measured_minus_simple=measured - simple,
                     corrected_formula=corrected,
                     corrected_matches=corrected == measured))

# original full-suite measurements from Phase 0
orig = [("deployed_B", 60, 60, 8, 781), ("deployed_A", 60, 60, 1, 3901)]
for name, k, m, lanes, measured in orig:
    G = math.ceil(k / lanes)
    simple = 1 + k + (k + 1) + m * (G + 2) + 1
    corrected = 3 * k + 1 + m * (G + 2)
    rows.append(dict(variant=name, k=k, m=m, lanes=lanes,
                     simple_formula=simple, measured=measured,
                     measured_minus_simple=measured - simple,
                     corrected_formula=corrected,
                     corrected_matches=corrected == measured))

with open(os.path.join(OUT, "cycle_formula_check.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    for r in rows:
        w.writerow(r)

# rewrite paper table cycles using the corrected formula
src = os.path.join(OUT, "results.csv")
data = list(csv.DictReader(open(src, encoding="utf-8")))
for r in data:
    k, m = int(r["n_features"]), int(r["n_sv"])
    r["cycles_A"] = 3 * k + 1 + m * (math.ceil(k / 1) + 2)
    r["cycles_B"] = 3 * k + 1 + m * (math.ceil(k / 8) + 2)
with open(os.path.join(OUT, "results_corrected_cycles.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
    w.writeheader()
    for r in data:
        w.writerow(r)

lines = []
for r in rows:
    print(json.dumps(r))
    lines.append(json.dumps(r))
print(f"ALL_CORRECTED_MATCH={all(r['corrected_matches'] for r in rows)}")
open(os.path.join(OUT, "cycle_check_console.txt"), "w", encoding="utf-8").write(
    "\n".join(lines) + f"\nALL_CORRECTED_MATCH={all(r['corrected_matches'] for r in rows)}\n")
