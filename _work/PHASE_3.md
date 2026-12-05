# PHASE 3 - Calibration and Abstention

Status: COMPLETE. Stopping here as instructed.

All outputs are research flags only, never a diagnosis and not a medical device.

## 1. Protocol frozen before test

File: `experiments/calibration/PROTOCOL_FROZEN.md`. Calibration fits and the abstention margin use
only out-of-fold predictions from the 102 train+validation subjects (5-fold grouped CV, seed 42).
The 19 test subjects are evaluated once after freezing. A wording correction to the margin rule
(s largest margin retaining at least 80 percent out-of-fold coverage) was written before any
usable test result was accepted; the first run, which selected margin 0, is discarded.

## 2. Command run

```
python experiments\calibration\study.py 2>&1 | Tee-Object -FilePath experiments\calibration\run_console.txt
```

Raw outputs:
- `experiments/calibration/run_console.txt`, `summary.txt`, `summary.json`
- `experiments/calibration/oof_train_predictions.csv`, `test_predictions.csv`
- `experiments/calibration/calibration_metrics.csv`, `reliability.png`, `paper_text.md`

## 3. Calibration results on 19 test subjects

From `run_console.txt` and `calibration_metrics.csv`:

| Method | Brier | ECE-5 | ECE-10 | Accuracy 95% CI |
|---|---:|---:|---:|---|
| uncalibrated sigmoid | 0.203287 | 0.161329 | 0.264060 | [0.5263, 0.8947] |
| Platt | 0.213295 | 0.068952 | 0.302920 | [0.5263, 0.8947] |
| isotonic | 0.246781 | 0.260821 | 0.313453 | [0.4737, 0.8947] |

No method is consistently better: Platt has the best ECE-5 but a worse Brier score than the
uncalibrated sigmoid, and isotonic is worst on both with 19 subjects. These numbers are weak and
must not be used to choose a clinical calibration method. Reliability diagrams are in
`reliability.png`.

## 4. Abstention

Deployed threshold in real units: -0.048532307. Out-of-fold training target coverage 0.80 gave
chosen margin 0.288000 real units, integer 4831838 in Q8.24, with out-of-fold coverage 0.803922.
On test (`run_console.txt`, `summary.json`): coverage 0.894737, abstention rate 0.105263,
accuracy on non-abstained subjects 0.705882 with 95% CI [0.4118, 0.8824].

In hardware this is one absolute-difference comparator against the margin, in addition to the
existing threshold comparator. No VHDL file was edited.

## 5. Problems encountered

- First margin search selected 0 because the grid started at 0 and every out-of-fold subject had
  a positive distance; abstention rate was 0. The search was corrected to take the largest margin
  retaining at least 80 percent coverage. The discarded run is not used for any reported number.
- With only 19 test subjects, all calibration and abstention confidence intervals are wide; this
  is stated in `paper_text.md`.

## 6. Open questions for Phase 4

- Random vectors must be generated from the empirical per-feature training distribution; define
  whether cross-feature correlation is preserved.
- Saturation-targeted vectors need instrumentation to count which stage actually saturated.
- Regression tests must include both previously fixed defects.

## 7. Stop

Phase 3 is complete. No later phase was started.
