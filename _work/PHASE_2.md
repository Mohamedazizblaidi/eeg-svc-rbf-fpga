# PHASE 2 - Pruning Study

Status: COMPLETE. Stopping here as instructed.

All outputs are research flags only, never a diagnosis and not a medical device.

## 1. Protocol frozen before test

File: `experiments/pruning/PROTOCOL_FROZEN.md`, written before any test-set number was computed.
Rule: a variant is unacceptable if grouped-CV AUC falls below deployed AUC minus one standard
error, or grouped-CV balanced accuracy falls below deployed BAcc minus one standard error.
Only passing variants are eligible for the 70 percent size-reduction target. Test subjects are
evaluated once after the rule is frozen; no choice is made from them.

## 2. Commands run

```
python experiments\pruning\study.py 2>&1 | Tee-Object -FilePath experiments\pruning\run_console.txt
python experiments\pruning\ghdl_confirm.py 2>&1 | Tee-Object -FilePath experiments\pruning\ghdl_confirm_console.txt
python experiments\pruning\cycle_check.py 2>&1 | Tee-Object -FilePath experiments\pruning\cycle_check_run.txt
python experiments\pruning\make_paper_table.py
```

Raw outputs:
- `experiments/pruning/run_console.txt`, `summary.txt`, `cv_results.csv`, `results.json`
- `experiments/pruning/results.csv`, `results_corrected_cycles.csv`, `paper_table.md`, `pareto.png`
- `experiments/pruning/ghdl_confirm_console.txt`, `ghdl_confirmation.json`
- `experiments/pruning/ghdl_variants/svdrop50/` and `features30/` (copies of RTL, generated
  weights package, variant vectors, `ghdl_console.txt`, `out.txt`, `status.txt`)
- `experiments/pruning/cycle_formula_check.csv`, `cycle_check_console.txt`

## 3. Deployed baseline and rule

From `run_console.txt`: recomputed deployed parameter bytes = 11794 (the export report states
12051; this study uses 11794 consistently). Train+validation n=102, test n=19.

Deployed grouped CV: AUC 0.852749, balanced accuracy 0.754902. Standard errors across 5 folds:
AUC 0.037154, BAcc 0.041034. Therefore unacceptable is AUC < 0.815595 or BAcc < 0.713868.
Four variants passed: `nusvc_budget_50`, `svdrop_50`, `features_40`, `features_30`.

## 4. Variants and test results

From `results.csv` and `paper_table.md` (test metrics computed once, after selection):

| Variant | SV | Feat | Bytes | Reduction % | CV AUC | CV BAcc | Test AUC [CI] | Test BAcc [CI] |
|---|---:|---:|---:|---:|---:|---:|---|---|
| deployed | 60 | 60 | 11794 | 0.0 | 0.8527 | 0.7549 | 0.7444 [0.489, 0.944] | 0.7389 [0.518, 0.917] |
| nusvc_budget_50 | 53 | 60 | 10940 | 7.2 | 0.8624 | 0.8039 | 0.7889 [0.548, 0.976] | 0.6389 [0.411, 0.839] |
| svdrop_50 | 50 | 60 | 10574 | 10.3 | 0.8631 | 0.7941 | 0.5444 [0.261, 0.800] | 0.5222 [0.295, 0.756] |
| features_40 | 60 | 40 | 9274 | 21.4 | 0.8558 | 0.7745 | 0.8111 [0.577, 1.000] | 0.7389 [0.528, 0.923] |
| features_30 | 60 | 30 | 8014 | 32.1 | 0.8262 | 0.7549 | 0.8111 [0.589, 0.988] | 0.7389 [0.528, 0.923] |

No variant reaches the 70 percent parameter-size reduction target. The best reduction is 32.1
percent (`features_30`). The deployed model was not replaced. Variant constants exist only under
`experiments/pruning/ghdl_variants/`.

## 5. GHDL confirmation and cycle formula finding

Two variants were simulated in GHDL with their own generated constants packages and 20 vectors
each. Both passed bit-exactly (`rc=0`, see `ghdl_confirmation.json` and each `ghdl_console.txt`).

| Variant | k | m | Measured cycles/vector B | Simple FSM formula | Corrected formula |
|---|---:|---:|---:|---:|---:|
| svdrop50 | 60 | 50 | 681 | 623 | 681 |
| features30 | 30 | 60 | 451 | 423 | 451 |
| deployed B | 60 | 60 | 781 | 723 | 781 |
| deployed A | 60 | 60 | 3901 | 3843 | 3901 |

Finding: the simple FSM formula `1 + k + (k+1) + m(G+2) + 1` undercounts by `k-2` handshake
cycles. The GHDL-confirmed formula `3k + 1 + m(G+2)` matches all four measured values exactly
(`ALL_CORRECTED_MATCH=True` in `cycle_check_console.txt`). `results_corrected_cycles.csv` and the
regenerated `paper_table.md` use the confirmed formula. This does not change any hardware file.

## 6. Problems encountered and fixed

- `golden_reference.py` hardcodes 60 SVs and 60 features; a local variable-count copy of the same
  arithmetic was written in `study.py`. The protected file was not edited.
- NuSVC nu grid started too high; widened to 0.003..0.9. The budget targets 40/30/20/15 all
  reached 28 support vectors at nu=0.003 and were reported with the achieved count, not the target.
- Variant GHDL run 1: vector file contained an ID string, causing an integer read failure
  (`@25ns integer read failure`). Fixed by writing numeric-only fields.
- Variant GHDL run 2: the core uses `INTERCEPT_Q_G`/`THRESHOLD_Q_G` generics, not the package
  constants; hardware used the original intercept and produced `-22720571` where the variant
  expected `-5136346`. Fixed by adding those generics to the variant testbench and forwarding
  them to the DUT. This was a phase-script bug, not a defect in the deployed core.
- Original simple cycle formula disagreed with measurement; corrected from four measurements.

## 7. Open questions for Phase 3

- Calibration must use out-of-fold training predictions only; no test data in margin choice.
- With 19 test subjects, calibration and abstention CIs will be wide and must be labelled weak.
- Phase 4 new vector sets must be generated without touching the existing vector files.

## 8. Stop

Phase 2 is complete. No later phase was started.
