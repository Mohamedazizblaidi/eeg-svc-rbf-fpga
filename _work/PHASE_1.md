# PHASE 1 - Float vs Fixed-Point Study

Status: COMPLETE. Stopping here as instructed.

All outputs are research flags only, never a diagnosis and not a medical device.

## 1. Protocol frozen before test evaluation

File: `experiments/float_vs_fixed/PROTOCOL_FROZEN.md`, written before any test-set number was
computed. It states: test subjects are never used for fitting or choosing; all sweeps use only the
102 train+validation subjects; the 19 test subjects are evaluated once at the end; bootstrap uses
2000 resamples with seed 42; float decision comes from the exported joblib pipeline without
refitting; fixed decision in real units is `decision_q / 2**24`.

## 2. Inputs re-read in this session

- `ml_project/src/models/finalize.py` lines 1-120: pipeline is StandardScaler -> SelectKBest(k=60)
  -> SVC(kernel=rbf, probability=True); exported to `models/exported/`.
- `ml_project/src/inference/predict.py` lines 1-53: exported inference files and feature mode.
- `ml_project/data/interim/subject_features.csv` header and row 1.
- `ml_project/data/interim/subject_feature_metadata.json` (rich feature group, 380 columns).
- `software_outputs/golden_reference.py`, `hw/vectors/formats.json`, `hw/vectors/*.mem`.

Model file used: `ml_project/models/exported/subject_feature_pipeline.joblib`.

## 3. Command run

```
cd "C:\Users\ACER\Downloads\EEG ADHD"
python experiments\float_vs_fixed\study.py 2>&1 | Tee-Object -FilePath experiments\float_vs_fixed\run_console.txt
```

Raw outputs:
- `experiments/float_vs_fixed/run_console.txt`
- `experiments/float_vs_fixed/summary.txt`
- `experiments/float_vs_fixed/subject_decisions.csv` (per-subject float and fixed values)
- `experiments/float_vs_fixed/results.json`
- `experiments/float_vs_fixed/results.csv` (89 configurations)
- `experiments/float_vs_fixed/pareto.png`
- `experiments/float_vs_fixed/paper_table.md`

Script: `experiments/float_vs_fixed/study.py`

## 4. Checks before trusting the sweep

From `run_console.txt`:

```
DEPLOYED-CONFIG CHECK: subjects=121 mismatches_vs_golden=0
GENERATED LUT depth=2049 mismatches_vs_exported=0 shift=5
```

The parameterized arithmetic at the deployed configuration reproduces the golden model on all
121 subjects. The analytically generated 2049-entry LUT reproduces the exported LUT exactly.

## 5. Float versus fixed

From `run_console.txt`, decisions in real units (fixed = q / 2**24):

| Subset | n | Bit agreement | Mean abs error | Max abs error |
|---|---:|---:|---:|---:|
| train+validation | 102 | 102/102 | 0.006560801 | 0.021937334 |
| test | 19 | 19/19 | 0.005941822 | 0.016534455 |

Test metrics, computed once after the protocol was frozen, with 2000 subject-level bootstrap
resamples and seed 42 (`results.json`):

| Model | AUC | AUC 95% CI | Balanced accuracy | BAcc 95% CI |
|---|---:|---|---:|---|
| float SVC | 0.733333 | [0.477778, 0.935937] | 0.738889 | [0.517827, 0.916667] |
| fixed golden | 0.744444 | [0.488889, 0.944444] | 0.738889 | [0.517827, 0.916667] |

The confidence intervals are wide and the AUC intervals include 0.5. No configuration was chosen
from these test numbers.

## 6. Sweep

89 configurations were evaluated on the 102 train+validation subjects only: 1 deployed, 48
one-factor variants (8 feature fractional bits, 8 support-vector fractional bits, 7 dual
fractional bits, 7 squared-distance widths, 6 exponent widths, 6 kernel widths, 6 accumulator
widths), 4 LUT depths (2049, 1024, 512, 256), and 36 joint-grid points.

`results.csv` records, for each configuration: all parameters, a parameter-storage proxy in bytes,
agreement with the float bit, ROC-AUC, balanced accuracy, and the number of saturation events.
`paper_table.md` lists the ten configurations with the highest train+validation balanced accuracy.
`pareto.png` plots storage proxy against balanced accuracy.

Important limitation: the train+validation subjects were used to fit the deployed model, so the
sweep AUC and balanced accuracy values (for example 0.9985 and 0.9902 at the deployed
configuration) are in-sample and are valid only for comparing numerical configurations, not as
generalisation estimates. Generalisation must come from grouped CV or the frozen test evaluation.

## 7. Problem encountered and fixed

The first run failed after computing the float/fixed comparison, before writing the sweep outputs:

```
ValueError: too many values to unpack (expected 2)
File "study.py", line 265, in main
```

Cause: for LUT depth 2049 the exported list was passed where the code expected a `(table, shift)`
tuple. Fix: pass `(lut, 5)` for the exported table. The full script was then re-run successfully;
`run_console.txt` contains the successful run. No number from the failed run is used.

## 8. Open questions for Phase 2

- "Unacceptable degradation" must be defined numerically before looking at any test result.
- The in-sample sweep numbers must not be used to claim model quality.
- Phase 2 must decide whether pruning uses the exported joblib pipeline with a reduced SVC budget
  or a separate fit; this must be done on training subjects only with grouped CV.

## 9. Stop

Phase 1 is complete. No later phase was started.
