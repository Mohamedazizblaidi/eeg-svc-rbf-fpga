# Explain It Tomorrow — Start Here

Everything in this folder is written in plain language. You do not need to be an expert to
explain the project after reading these.

**The single most important sentence:**
> We built a small, integer-only version of the ADHD research classifier for FPGA use. The
> bundled synthetic verification cases match the original Python model; historical aggregate
> participant-level verification results are documented separately.

**The most important safety sentence (say it every time):**
> This is a research flag only. It is not a diagnosis and not a medical device.

---

## Read in this order

| # | File | What it answers | Read time |
|---|---|---|---|
| 1 | `01_one_page.md` | The whole story in one page | 2 min |
| 2 | `02_dataset.md` | What data we had and what we were predicting | 2 min |
| 3 | `03_model.md` | What the SVC-RBF model actually is | 3 min |
| 4 | `04_fixed_point.md` | Why we use integers instead of decimals | 2 min |
| 5 | `05_hardware.md` | How the chip design works | 3 min |
| 6 | `06_two_architectures.md` | The two versions (small vs fast) | 2 min |
| 7 | `07_bugs_found.md` | The two bugs we found and fixed | 3 min |
| 8 | `08_verification.md` | What we tested and what passed | 3 min |
| 9 | `09_predictions.md` | How to get predictions from the hardware model | 2 min |
| 10 | `10_honest_limits.md` | What we must NOT claim | 3 min |
| 11 | `11_oral_script.md` | A 5-minute script you can read aloud | 5 min |
| 12 | `12_likely_questions.md` | Questions people ask + simple answers | 5 min |
| 13 | `13_file_map.md` | Where files are and which commands to run | 3 min |
| 14 | `14_full_project_diagram.md` | Mermaid diagrams of the whole project | 3 min |
| 15 | `15_open_source_flow.md` | Finish simulation + estimates with small free tools | 3 min |
| 16 | `16_what_is_missing.md` | What we do NOT have, and exactly what to say | 2 min |
| 17 | `17_new_additions.md` | Slide deck, one-pager, figures, demo app, edge cases | 3 min |

If you only have 10 minutes: read `01_one_page.md`, `11_oral_script.md`, and `10_honest_limits.md`.
If you want one picture for a slide, open `14_full_project_diagram.md`.

---

## The three numbers people usually ask for

| Question | Answer | Where it comes from |
|---|---|---|
| How many subjects? | 121 (61 ADHD, 60 Control) | `ml_project/reports/final_report.md` |
| How well does the model work? | Balanced accuracy 0.739 on 19 test subjects, wide CI [0.518, 0.917] | same report — **not conclusive**, say the CI out loud |
| Is the hardware bit-exact? | The 8 bundled synthetic cases match golden; historical 2,146-vector GHDL runs passed, but those inputs are not distributed | `HARDWARE_VERIFICATION.md` |

## The one thing you must never say

Do not give a hardware resource or speed number (LUTs, DSPs, MHz, watts). No valid synthesis
was ever completed, so **no such number exists**. If asked, say:
"We could not finish synthesis because Vivado had to be removed after an SSD failure, so I will
not quote any hardware figures."

Research flag only — never a diagnosis, not a medical device.
