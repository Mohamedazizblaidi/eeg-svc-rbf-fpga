# 17. New Things Added to the Project

Four small additions, all made without installing large tools.

## 1. Presentation pack (for tomorrow)

| File | What it is |
|---|---|
| `hw/figures/PROJECT_TALK.pptx` | 9-slide deck: problem, model, hardware, bugs, verification, honest limits |
| `hw/figures/PROJECT_ONE_PAGER.pdf` | One-page summary with a results table |

Open the PPTX in PowerPoint and the PDF in any PDF reader. Both were generated from verified
facts only. If you change a number, regenerate with:
```bat
python hw\verify\make_presentation_pack.py
```

## 2. Figures from existing results

| File | What it shows |
|---|---|
| `hw/figures/open_source_cells.png` | Rough cell counts, Architecture A vs B |
| `hw/figures/open_source_cell_breakdown.png` | Cell types breakdown |
| `hw/figures/simulated_latency.png` | Measured simulation latency: 39.01 µs vs 7.81 µs at the 100 MHz target |

These are **not Vivado figures**. The titles say so. Regenerate with:
```bat
python hw\verify\make_result_figures.py
```

## 3. Interactive prediction demo

```bat
hw\verify\run_prediction_app.bat
```
or
```bat
streamlit run hw\verify\prediction_app.py
```

A browser page opens. It shows 60 input boxes (pre-filled with vector 0) and a **Predict** button.
The result is the decision value and bit from the bit-exact hardware model.

It is a research demo, not a clinical tool. The page says this at the top.

## 4. Edge-case vectors

```bat
python hw\verify\edge_cases.py
```

Creates `hw/vectors/edge_cases.txt` with 8 synthetic cases: all zeros, all maximum, all minimum,
alternating extremes, a single huge peak, a ramp, near-mean values, and mixed small values.

Result: **8 vectors, 0 mismatches** against the independent golden model. This shows the fixed-point
saturations behave correctly at their boundaries.

## One command to remember

```bat
python hw\verify\rtl_audit.py
python hw\verify\rtl_emulator.py
python hw\verify\edge_cases.py
python hw\verify\make_result_figures.py
python hw\verify\make_presentation_pack.py
```

All of these are fast and use only Python libraries already on the PC.

Research flag only — never a diagnosis, not a medical device.
