# Phase 1 frozen protocol (written before any test-set evaluation)

Research flag only. Never a diagnosis, not a medical device.

1. The 19 test subjects in `ml_project/data/splits/test_subjects.csv` are never used for fitting,
   selection, threshold choice, margin choice, sweep decisions or pruning choices in Phase 1.
2. All one-factor sweeps and the joint grid are evaluated only on the 102 train+validation
   subjects. Subject identifiers are the bootstrap units.
3. The 19 test subjects are evaluated once, at the end, for the deployed configuration only. No
   choice is made from that evaluation.
4. Float reference: `ml_project/models/exported/subject_feature_pipeline.joblib`, applied to the
   `rich` feature columns of `ml_project/data/interim/subject_features.csv`, using
   `decision_function` (real units). The joblib file is not refitted.
5. Integer reference: `software_outputs/golden_reference.py` on the 60 Q10.14 inputs of the
   matching `subj:<ID>` vector in `hw/vectors/test_vectors.txt`. Decision value in real units is
   `decision_q / 2**24` (`acc_frac` in `formats.json`).
6. Bits: float bit = 1 if decision_function > 0; fixed bit = exported golden bit.
7. Metrics: ROC-AUC and balanced accuracy with 95% subject-level bootstrap intervals, 2000
   resamples, `numpy.random.default_rng(42)`, resampling subject indices with replacement.
8. Error: mean and maximum absolute decision-value difference in real units, reported separately
   for train+validation and test, never used to choose a configuration.
9. The deployed configuration must reproduce the golden outputs exactly before any sweep result is
   trusted. If it does not, the study stops and the disagreement is reported as a defect.
10. No Vivado tool or Vivado number is used or cited anywhere in this phase.
