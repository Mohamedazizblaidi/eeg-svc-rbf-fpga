# PHASE 0 - Baseline and Inventory

Status: COMPLETE. Stopping here as instructed.

All outputs are research flags only, never a diagnosis and not a medical device.

## 1. Files re-read before any work

The following were opened and read in this session, not recalled from memory:

- `software_outputs/golden_reference.py` (integer golden model, 67 lines)
- `hw/verify/rtl_emulator.py` (RTL mirror emulator, 141 lines)
- `hw/verify/open_source/ghdl_flow.py` (GHDL flow driver, 277 lines)
- `hw/vectors/formats.json` (fixed-point constants)
- `software_outputs/EXPORT_REPORT.md` lines 55-89 (fidelity and classification summary)
- `ml_project/data/splits/test_subjects.csv` (frozen 19-subject test split)
- `software_outputs/fp64_reference_outputs.csv` header and first rows
- `hw/vectors/test_vectors.txt` (vector identifiers)
- `Explanation/` directory listing

Path correction: the explanation folder is named `Explanation/`, not `EXPLAIN_TOMORROW/`. All
18 explanation files are present in `Explanation/`. No files were lost.

## 2. Baseline GHDL full suite (reproduced)

Commands, each run from the project root:

```
python hw\verify\open_source\ghdl_flow.py --step sim --lanes 8 --ghdl "C:\tools\bin\ghdl.exe" 2>&1 | Tee-Object -FilePath _work\phase0_ghdl_L8.txt
python hw\verify\open_source\ghdl_flow.py --step sim --lanes 1 --ghdl "C:\tools\bin\ghdl.exe" 2>&1 | Tee-Object -FilePath _work\phase0_ghdl_L1.txt
```

Raw console output:
- `_work/phase0_ghdl_L8.txt`
- `_work/phase0_ghdl_L1.txt`
- full simulator logs: `hw/build/ghdl/ghdl_sim_L8.log`, `hw/build/ghdl/ghdl_sim_L1.log`

Results:

| Architecture | Vectors | Mismatches | Status | Cycles/vector (min=mean=max) |
|---|---:|---:|---|---:|
| B (8 lanes) | 2146 | 0 | PASS 2146 0 0 | 781 |
| A (1 lane) | 2146 | 0 | PASS 2146 0 0 | 3901 |

Baseline reproduced exactly. No defect found.

## 3. What the 2146 vectors are

Inventory script: `_work/phase0_inventory.py`
Raw output: `_work/phase0_inventory.txt`
Paper-ready paragraph: `_work/phase0_paper_paragraph.txt`

Counts computed from `hw/vectors/test_vectors.txt`:

| Group | Count |
|---|---:|
| subject | 121 |
| perturb | 2000 |
| boundary | 20 |
| edge | 3 |
| error_subject | 2 |
| total | 2146 |

The frozen test split (`ml_project/data/splits/test_subjects.csv`) contains 19 subject IDs.
Comparing the last identifier token of every vector with that split:

- vectors derived from test subjects: 335
- vectors not derived from test subjects: 1811
- from test by group: subject 19, perturb 305, boundary 9, error_subject 2

The vectors are equivalence-test inputs generated from all 121 subjects plus perturbations and
edge cases, not an independent performance dataset. No fitting, selection, threshold, margin or
pruning decision may use them. Classification performance is reported only on the untouched
19-subject test set.

## 4. The constant 4546

Computed in `_work/phase0_inventory.py`, raw output `_work/phase0_inventory.txt`.

Source of gamma: `ml_project/reports/final_report.md`, section 11, value 0.004335.
`formats.json` gives `gamma_mult=4546`, `shift_t=30`, `t_frac=12`, `d2_frac=22`.

One-sentence explanation: 4546 is the integer approximation `round(gamma * 2^20)`, so multiplying
the squared-distance accumulator by 4546 and shifting right by 30 converts a squared distance in
units of 2^-22 into an exponent argument in units of 2^12, because 22 - 12 = 10 and the remaining
2^10 is absorbed by the shift.

Numerical verification: over k = 0..40, the only k with `round(gamma * 2^k) == 4546` is k = 20;
`gamma * 2^20 = 4545.576960000`, which rounds to 4546. No other k matched.

## 5. Tool versions

Script: `_work/phase0_versions.py`
Raw output: `_work/phase0_versions.txt`

| Tool | Version |
|---|---|
| Python | 3.13.14 |
| numpy | 2.2.6 |
| pandas | 2.3.3 |
| scipy | 1.16.1 |
| scikit-learn | 1.7.2 |
| matplotlib | 3.10.8 |
| streamlit | 1.40.2 |
| reportlab | 4.4.5 |
| python-pptx | 1.0.2 |
| GHDL | 7.0.0-dev (Dunoon edition), mcode JIT backend |
| Yosys | 0.71, YoWASP WebAssembly build via `yowasp-yosys` |
| nextpnr-xilinx | NOT FOUND |
| openFPGALoader | NOT FOUND (not installed) |
| pdflatex | NOT FOUND |

Model file located: `ml_project/models/exported/raw_eeg_pipeline.joblib`, exists=True.

## 6. Problems encountered

- Shell execution was denied twice while the Architecture A simulation ran in the background
  (`pwsh.exe: Access is denied`). No result was lost; version capture was deferred until the
  background run finished, then completed successfully.
- Two GHDL assertion warnings appear at time 0 from `numeric_std` metavalue comparisons. They are
  emitted during initialisation and did not affect the PASS result. Not investigated in Phase 0.
- `nextpnr-xilinx`, `openFPGALoader` and `pdflatex` were absent during this phase.

## 7. Open questions for the next phases

- Phase 1 needs the float decision function of the deployed sklearn model. The joblib path is
  confirmed, but the exact preprocessing call order must be read from the ML project source before
  comparing floats to golden decisions.
- Phase 2 pruning rule ("unacceptable degradation") must be written down before any test-set
  evaluation, as required.
- Phase 4 must decide whether new random vectors use the empirical per-feature training
  distribution independently or preserve cross-feature correlation.
- Phase 5 needs the exact install route for nextpnr-xilinx and prjxray (WSL2 or Docker) before any
  place-and-route numbers can be claimed.

## 8. Stop

Phase 0 is complete. No later phase was started.
