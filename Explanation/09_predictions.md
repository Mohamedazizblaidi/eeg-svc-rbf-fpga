# 9. How to Get Predictions From the Hardware Model

## The tool

`hw/verify/predict.py` drives the bit-exact hardware model and writes a CSV of predictions.

Run:
```bat
cd "C:\Users\ACER\Downloads\EEG ADHD"
python hw\verify\predict.py
```

Output:
```
PREDICT: vectors=2146 golden_labeled=2146 agreements=2146
PREDICT: PASS -- all labeled predictions match golden exactly
```

## The output file

`hw/reports/hardware_predictions.csv` looks like this:

| column | meaning |
|---|---|
| `index` | row number |
| `id` | subject / case name from the vector file |
| `hardware_decision_q` | raw decision score from the hardware model (integer) |
| `hardware_bit` | 0 = Control, 1 = ADHD |
| `expected_q` | golden raw score, when the input file has labels |
| `expected_bit` | golden bit, when the input file has labels |
| `agrees_with_golden` | 1 if both value and bit match, blank for unlabeled input |

A sample of real rows:

```
0, subj:v10p,  16813527, 1, 16813527, 1, 1
1, subj:v12p,  16766503, 1, 16766503, 1, 1
2, subj:v14p,  16032077, 1, 16032077, 1, 1
```

## IMPORTANT: what the "agreements" number is NOT

`2146/2146 agreements` means **hardware equals golden**. It is a correctness check.

It is **not** accuracy, and it must never be presented as accuracy. The vector file mixes:
- 121 original subjects,
- 2,000 perturbed variants,
- edge, boundary, and error cases.

So the agreement number says nothing about how well the classifier diagnoses ADHD.

## Predicting on new data

The tool accepts three line formats:

```
<id> <expected_q> <expected_bit> <60 raw inputs>   <- test_vectors.txt format
<expected_q> <expected_bit> <60 raw inputs>        <- tb_input.txt format
<60 raw inputs>                                    <- unlabeled data
```

Example:
```bat
python hw\verify\predict.py --input my_new_vectors.txt --output my_predictions.csv
```

New inputs must be the same 60 selected features, in the same signed 24-bit fixed-point format
used by the deployed model. The raw EEG-to-feature extraction still happens outside this project.

Research flag only — never a diagnosis, not a medical device.
