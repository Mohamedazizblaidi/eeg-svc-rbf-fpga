# PHASE 4 - Additional Verification Vectors and Regression

Status: COMPLETE (two runs needed a longer stop-time budget and were rerun).
Research flag only. Never a diagnosis, not a medical device.

## 1. Protocol frozen before generation

File: `tb_extra/PROTOCOL_FROZEN.md`. Original files in `hw/vectors/` were not modified; new vector
sets were written only to `tb_extra/vectors/`. Random vectors are sampled from the per-feature
empirical distribution of the 102 train+validation subjects (features sampled independently;
loss of cross-feature correlation is a stated limitation). Saturation-targeted vectors and edge
cases were built from training-derived data only. Golden model and RTL mirror were required to
agree before any GHDL run.

## 2. Vectors generated and checked

Command: `python tb_extra\generate_sets.py` (output in `tb_extra/generation_console.txt`).

| Set | Vectors | Golden vs RTL mirror agreement |
|---|---:|---:|
| random5000 | 5000 | 5000 / 5000 |
| sat1000 | 1000 | 1000 / 1000 |
| edge | 66 | 66 / 66 |

Total 6,066 vectors, 0 mismatches. Saturation events counted with a copy of the deployed
arithmetic: `feature_sat16` = 8000 in sat1000 and 224 in edge; `t_sat17` = 249 and
`t_clamp_lut` = 250 in edge. Bounds in `tb_extra/saturation_bounds.json` show
`distance_sat40`, `kernel_clip` and `acc_48bit_overflow` are unreachable from the input domain.

## 3. GHDL verification

- Architecture B smoke test on the 66-vector edge set passed: `PASS 66 0 0`
  (`tb_extra/smoke_edge_B.txt`).
- Full A/B run (`tb_extra/run_ghdl.py`, console in `tb_extra/run_ghdl_console.txt`):

| Set | Lanes | Status | Result |
|---|---:|---|---|
| random5000 | 8 | PASS 5000 0 0 | pass |
| random5000 | 1 | PASS 5000 0 0 | pass |
| sat1000 | 8 | PASS 1000 0 0 | pass |
| sat1000 | 1 | PASS 1000 0 0 | pass after rerun with corrected budget |
| edge | 8 | PASS 66 0 0 | pass after rerun with corrected budget |
| edge | 1 | PASS 66 0 0 | pass |

  All six runs now pass with zero mismatches. The two initial failures were budget cutoffs, not
  logic errors: logs contained no error assertion, only `metavalue` warnings also present in
  passing runs. The stop-time formula was too tight (1.5x estimate + 1 ms); it was corrected to
  3x + 5 ms in `tb_extra/run_ghdl.py` and both cases were rerun
  (`tb_extra/rerun_two_console.txt`: sat1000 L1 stop 122 ms, edge L8 stop 6 ms). No number from a
  truncated run is used.
- Restart-mid-sequence test (`tb_extra/restart_work/tb_restart.vhd`, runner
  `tb_extra/run_restart.py`, console `tb_extra/restart_console.txt`): **PASS 10 0**, rc=0. Two
  5-vector batches with a reset between them, confirming the per-vector accumulator clear (D2)
  survives a mid-sequence reset.

## 4. Regression list

`tb_extra/REGRESSION_LIST.md` records both fixed defects:
- D1: exact self-match produced kernel 0 instead of 65536 (exp_lut boundary conversion); caught
  by the `sv_0` to `sv_59` edge vectors.
- D2: coefficient accumulator not cleared per vector (error equalled the sum of all previous
  sums); caught by any multi-vector set, especially `random5000`.

## 5. Files that stand as verified results

- `tb_extra/PROTOCOL_FROZEN.md`
- `tb_extra/generation_console.txt`, `tb_extra/generation_summary.json`
- `tb_extra/vectors/random5000.txt`, `sat1000.txt`, `edge.txt`, `edge_labels.txt`
- `tb_extra/saturation_bounds.py`, `saturation_bounds.json`, `saturation_bounds_console.txt`
- `tb_extra/REGRESSION_LIST.md`
- `tb_extra/smoke_edge_B.txt`, `tb_extra/run_ghdl_console.txt`, `tb_extra/rerun_two_console.txt`
- `tb_extra/restart_console.txt`, `tb_extra/restart_summary.json`
- `tb_extra/verification_summary.csv` (all six PASS; the two rerun rows carry the corrected budgets)
- `tb_extra/generate_sets.py`, `run_ghdl.py`, `run_restart.py`, `restart_work/tb_restart.vhd`

## 6. Cleanup / GitHub guidance

The subagent inventory found the project comfortably under the 5 GB GitHub limit, provided
generated artifacts are excluded. Largest regenerable areas: `hw/build/`, `tb_extra/ghdl_work/`,
`tb_extra/vectors/`, `ml_project/experiments/*.npz|npy`, `ml_project/models/*.joblib|pkl`,
`catboost_info/`. Core files worth keeping include `Dataset/adhdata.csv`, all source
(`hw/rtl`, `hw/tb`, `hw/tcl`, `paper`, `ml_project/src`, `experiments` scripts and results), and
the frozen protocol documents. A root `.gitignore` now excludes the regenerable artifacts,
including `tb_extra/ghdl_work/`, `tb_extra/vectors/` and `*_console.txt`; if the verification
evidence must be committed despite being regenerable, use `git add -f` on those specific files.
No project files were deleted here: the user intends to delete the whole project for storage, so
in-place cleanup would only discard the evidence backing this report.

## 7. Stop

Phase 4 is complete with all verification results recorded. No later phase was started.
