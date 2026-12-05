"""Regenerate Phase 2 paper table with GHDL-confirmed cycle counts."""
import csv
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "experiments", "pruning")
rows = list(csv.DictReader(open(os.path.join(OUT, "results_corrected_cycles.csv"), encoding="utf-8")))
with open(os.path.join(OUT, "paper_table.md"), "w", encoding="utf-8") as f:
    f.write("| Variant | SV | Feat | Bytes | Reduction % | CV AUC | CV BAcc | Test AUC [95% CI] | Test BAcc [95% CI] | Cycles A | Cycles B | Passes rule |\n")
    f.write("|---|---:|---:|---:|---:|---:|---:|---|---|---:|---:|---|\n")
    for r in rows:
        f.write(f"| {r['variant']} | {r['n_sv']} | {r['n_features']} | {r['param_bytes']} | "
                f"{float(r['reduction_pct']):.1f} | {float(r['cv_auc']):.4f} | {float(r['cv_bacc']):.4f} | "
                f"{float(r['test_auc']):.4f} [{float(r['test_auc_ci_lo']):.3f}, {float(r['test_auc_ci_hi']):.3f}] | "
                f"{float(r['test_bacc']):.4f} [{float(r['test_bacc_ci_lo']):.3f}, {float(r['test_bacc_ci_hi']):.3f}] | "
                f"{r['cycles_A']} | {r['cycles_B']} | {r['passes_rule']} |\n")
print("paper_table.md regenerated with GHDL-confirmed cycles")
