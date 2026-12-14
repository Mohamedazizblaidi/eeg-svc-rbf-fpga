# 9. How to Get Predictions From the Hardware Model

## The tool

`hw/verify/predict.py` runs the bit-exact hardware model against a vector file and writes a local
CSV of results.

Run:
```bat
cd "<repository-root>"
python hw\verify\predict.py
```

By default, the tool uses the bundled synthetic edge cases. It reports exact agreement with the
golden model for those vectors. The generated `hw/reports/hardware_predictions.csv` is ignored by
Git and should remain local if run on participant-derived input.

## Input formats

The tool accepts:

```
<name> <expected_q> <expected_bit> <60 raw inputs>
<expected_q> <expected_bit> <60 raw inputs>
<60 raw inputs>
```

The first format is used by local generated subject vectors; those vectors contain participant
identifiers and must not be committed. New inputs must be the same 60 selected features, in the
same signed 24-bit fixed-point format used by the deployed model. Raw EEG-to-feature extraction
still happens outside this project.

Example:
```bat
python hw\verify\predict.py --input my_local_vectors.txt --output my_local_predictions.csv
```

**Hardware/golden agreement is a correctness check, not classification accuracy.** Classification
metrics are reported separately in `ml_project/reports/final_report.md`.

Research flag only — never a diagnosis, not a medical device.
