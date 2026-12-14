# Stage 1 Export Report — SVC-RBF golden fixed-point model

**Research flag, never a diagnosis, not a medical device.**

## Model
SVC-RBF from `ml_project/models/best_model/model.joblib`, unchanged. C=31.43, gamma=0.004335281795,
classes [0, 1] (0=Control, 1=ADHD), probability=True, n_SV=60 (33 Control / 27 ADHD).
Float64 check: sum dual_i*exp(-gamma*||x_scaled-sv_i||^2)+intercept reproduces
`decision_function` on all 121 subjects with max error 2.069e-13.

## Decision rule
Software `predicted` = ADHD when `predict_proba()>=0.5`. libsvm's closed-form sigmoid is
p=1/(1+exp(A*f+B)), A=-1.502187185, B=-0.072904650, but it is fit on internal CV folds so it is only
approximate (max error 0.0337); the exact software labels come from `predict_proba`.
Equivalent decision threshold t*=-B/A=-0.048532334. Hardware emits the decision value and bit
`decision > t*`. Over all 121 subjects: `SVC.predict()` (f>=0) vs software p>=0.5 disagreements
0 -> []; hardware bit vs software 0 ->
[]; among the 19 test subjects hardware disagreements =
[].

## Formats (see formats.json)
raw Q10.14 (24-bit); mean Q10.14 (24-bit); inv_scale Q12.12 (24-bit); scaled Q4.11 (shift 15); d2 40-bit (2^-22 units);
gamma_mult=4546 with shift 30; t Q5.12 (17-bit) clipped to LUT range;
exp LUT depth 2049, 16-bit Q0.16, step 2^-7, linear interpolation, saturates to 0 beyond
t=15.99; dual Q8.8; kernel Q0.16; 48-bit accumulator Q8.24; intercept_q=-30735621;
threshold_q=-814237. Scaler folding is algebraically exact but NOT folded (documented in
formats.json) so exported mean/inv_scale map directly to the fitted pipeline.

Rounding: arithmetic floor right shift; rounding-to-nearest adds (1<<(s-1)) before shift; all values
saturated to the declared signed two's-complement width. No floats in the inference path.

## Ranges measured on TRAIN subjects only (84)
{
 "raw_selected": {
  "min": -0.7359498745893986,
  "max": 50.0
 },
 "scaled_feature": {
  "min": -4.270503828826973,
  "max": 4.75647873910224
 },
 "d2": {
  "min": 0.0,
  "max": 755.2959698267223
 },
 "t": {
  "min": 0.0,
  "max": 3.274420867790077
 },
 "kernel": {
  "min": 0.03783877653937638,
  "max": 1.0
 },
 "dual": {
  "min": -31.428808908401084,
  "max": 31.428808908401084
 },
 "partial_sum": {
  "min": -2.1835083087037184,
  "max": 4.635161602618375
 },
 "decision": {
  "min": -4.015494072093678,
  "max": 2.8031758392283295
 }
}

## Historical fidelity (participant-derived inputs not distributed)
Vectors=2146. max|decision error|=0.023604, mean|error|=0.005849,
decision flips=0. The historical evaluation included participant-derived vectors and perturbations.
Individual inputs and results are intentionally not included in this release.

## Classification (19 held-out test subjects only; bootstrap 95% CI)
float64: AUROC=0.7333 CI [0.47777777777777775, 0.9359374999999998],
sens=0.7000 CI [0.375, 1.0],
spec=0.7778 CI [0.5, 1.0].
fixed-point: AUROC=0.7444 CI [0.48888888888888893, 0.9444444444444444],
sens=0.7000, spec=0.7778.
With 19 subjects the intervals are wide; the AUROC CI includes 0.5 — differences are not statistically
conclusive. CV folds (reporting only, 5x5 grouped, all 121 subjects): AUROC mean 0.8428
SD 0.0135, sensitivity 0.7725,
specificity 0.7843.

## Storage
{
 "float64_joblib_bytes": 47581,
 "sv_bytes": 7200,
 "dual_bytes": 120,
 "mean_bytes": 180,
 "inv_scale_bytes": 180,
 "exp_lut_bytes": 4355,
 "intercept_bytes": 8,
 "threshold_bytes": 8,
 "fixed_total_bytes": 12051,
 "reduction_pct": 74.67266345810302
}

## Limitations
Feature extraction (380 -> 60 selected) stays in software on the host; hardware accepts the 60-feature
subject-level vector only. No clinical claim. No Vivado numbers in this stage — LUT/FF/timing/power
will be parsed from real reports in later stages.
