# 10. What We Must NOT Claim

This page protects you. Read it before any presentation or discussion.

## Always say this

> "This produces a research flag, not a diagnosis. It is not a medical device."

Say it at the start and, if there is time, at the end.

## Things we cannot say

| Do NOT say | Why | Say instead |
|---|---|---|
| "The chip uses X LUTs / Y DSPs" | No valid synthesis ever completed | "Hardware figures are not measured yet." |
| "It runs at X MHz / reaches X Fmax" | Same reason; 100 MHz is a design target only | "100 MHz is the target clock, not a proven result." |
| "It uses X watts" | No power report exists | "Power was not measured." |
| "The FPGA is 100% accurate" | Confusing equivalence with accuracy | "The bundled synthetic cases match the golden model; aggregate ML accuracy is reported separately." |
| "This detects ADHD" | No clinical validation, wide confidence intervals | "It reproduces a research classifier's output." |
| "The model works well" without the interval | Test balanced accuracy 0.739 has CI [0.518, 0.917] | Quote the value **and** the interval, then say it is not conclusive. |
| "The earlier synthesis results prove it fits" | That synthesis ran on a core that still had bug 1 | "That result is invalid and was discarded." |

## Scientific limits (from the ML work)

- 121 subjects, only **19 in the untouched test set**. Confidence intervals are wide.
- Test ROC-AUC is 0.733 with 95% CI **[0.478, 0.936]** — the interval includes 0.5, so on this
  small test set discrimination is **not statistically conclusive**.
- Five test errors out of 19; two were high-confidence errors.
- No external validation cohort, no demographic or medication metadata, so subgroup analysis is
  impossible.
- The EEG channel values have undocumented units. Measurement validity cannot be established
  from the file alone.
- The dataset assessment rated it **CONDITIONALLY READY for subject-level research only** and
  **NOT READY for clinical use**.
- Learned support-vector parameters are retained to keep the hardware model runnable; they are
  transformed training data, and no privacy-preserving training guarantee is claimed.

## Engineering limits (from the hardware work)

- The core takes 60 already-extracted features. It does not process raw EEG.
- Only inference is implemented. No training on the chip.
- Historical post-fix HDL simulation of 2,146 participant-derived vectors passed with GHDL for both
  architectures. Those vectors are not included; the current public baseline is synthetic.
- Vivado synthesis, implementation, and timing closure were not completed after Vivado was removed.
  Open-source estimates exist, but they are not vendor numbers.

## If someone asks for a number you do not have

The safest answer:
> "I don't have a measured value for that, so I won't guess. What I can show you is the exact
> equivalence check against the Python golden model."

That answer is honest and holds up under questioning.

Research flag only — never a diagnosis, not a medical device.
