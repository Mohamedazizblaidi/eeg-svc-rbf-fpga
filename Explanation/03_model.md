# 3. The Model — SVC-RBF, Explained Simply

## What is SVC?

SVC stands for **Support Vector Classifier**. You can picture it as a voting system:

1. During training, the model picks a set of representative examples. These are called
   **support vectors**. Our model uses **60** of them.
2. Each support vector gets a **weight** (how strongly its vote counts).
3. To classify a new subject, the model compares the new subject to every support vector, turns
   each comparison into a similarity score, multiplies by that support vector's weight, and adds
   everything up.
4. If the total is above a threshold, the answer is ADHD; otherwise Control.

## What does RBF mean?

RBF = **radial basis function**, a fancy name for the Gaussian (bell-curve) similarity:

```
similarity = exp( -gamma × distance² )
```

- If two subjects are very similar, distance ≈ 0, similarity ≈ 1.
- If they are very different, distance is large, similarity ≈ 0.

`gamma` controls how quickly similarity falls off. Our deployed model has:

| Setting | Value |
|---|---|
| C | 31.43 |
| gamma | 0.004335 |
| Support vectors | 60 |
| Features per vector | 60 |

C and gamma were chosen by a hyperparameter search with grouped cross-validation — not by
tuning on the test set.

## What is the decision value?

The model does not output just 0 or 1. It outputs a **signed score** (the weighted sum). A bit is
produced by comparing that score with a threshold:

```
bit = 1  if  decision_value > threshold
```

The hardware keeps the raw score and the bit. The raw score is useful for research (for example,
checking borderline subjects), but it is still not a probability or a diagnosis.

The retained support-vector values are transformed training data used as model parameters. Their
privacy and redistribution status has not been independently established; see the release note in
the root README.

## How well does it work? (from `ml_project/reports/final_report.md`)

| Evaluation | Balanced accuracy | ROC-AUC |
|---|---:|---:|
| 5×5 repeated grouped CV (102 subjects) | 0.778 ± 0.031 | 0.843 ± 0.013 |
| Untouched 19-subject test set | 0.739 [0.518, 0.917] | 0.733 [0.478, 0.936] |

Test confusion matrix: TN=7, FP=2, FN=3, TP=7.

**Say the confidence intervals out loud.** The test set has only 19 subjects, the intervals are
wide, and the ROC-AUC interval includes 0.5. That means discrimination on this small test set is
**not statistically conclusive**. This is a research result, not a validated clinical tool.

## Why is this model good for hardware?

- Fixed number of operations: 60 comparisons, 60 weighted additions.
- Only simple arithmetic: subtraction, multiplication, a table look-up, addition.
- No training on the chip — inference only.

That is why we could copy it into VHDL without changing it.

Research flag only — never a diagnosis, not a medical device.
