# STAGE 0 — Historical Workspace / Software-Output Inspection

Status: **HISTORICAL — participant-level files referenced below are not included in this release.**

## What was requested
Inspect `[PATH_TO_SOFTWARE_PROJECT]` and report: weights format, scaler, feature order,
threshold. The literal placeholder was supplied instead of a real path.

## What is present in this workspace
Only these top-level directories: `Dataset/`, `dataset_assessment/`, `ml_project/`,
`catboost_info/`, and `machine-learning-project.md`.

The only software output folder is `ml_project/`, from the prior subject-level ML project:

| Item | Observed in `ml_project/` | Expected per hardware brief |
|---|---|---|
| Model | `models/best_model/model.joblib` — SVC-RBF pipeline, 47,581 bytes | MLP 45-32-16-2, 2,034 parameters |
| Test AUROC | 0.7333 (subject-level) | 0.827 (subject-level) |
| Feature count / order | 380 engineered features (first: `Fp1__log_std`, `Fp1__log_mad`, …) | 45 regional EEG features, 2 s windows |
| Weights | No MLP weight arrays, no `.h5`/`.pt`/`.npz` weights, no `.mem`, no generated VHDL weight package | Explicit MLP weights needed for ROM |
| Scaler | Inside the joblib pipeline only (no standalone scaler file) | Standalone scaler required |
| Threshold | 0.5 used for reporting; only `threshold_analysis.png` exists, no threshold artifact | Calibrated threshold artifact |
| Labels / IDs | Subject-level predictions existed in the prior local run; removed from the public working tree | Test labels and participant identifiers are not distributed |

These are different models. `ml_project/` cannot be used as the golden model for the MLP.

## Conclusion
No folder matching the described software outputs exists inside the permitted workspace, and the
path is a placeholder. Per the strict folder-scope rule, nothing outside this folder was inspected.

## Required to unblock
Provide the real path to the completed software output folder, or copy those outputs into this
folder (e.g. `software_outputs/`). Required contents: MLP weights (45×32, 32×16, 16×2 plus
biases), scaler (mean/scale or min/max) with exact feature order, test feature vectors with
2 s windows, labels, subject IDs, calibration and operating threshold.

## How to resume
After the path is supplied, this stage will be re-run and `STAGE_0.md` updated with the actual
weights format, scaler parameters, feature order and threshold. Then STAGE 1 (fixed-point golden
model in Python) will begin, subject to approval.
