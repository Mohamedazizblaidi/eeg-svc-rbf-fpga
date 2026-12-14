# Phase 0 — Historical Baseline and Inventory

The earlier Phase 0 verification used participant-derived vectors. Its aggregate GHDL results
remain in this historical note; participant identifiers, vectors, per-vector predictions and
local environment captures have been removed from the public working tree.

## Aggregate historical result

The pre-cleanup 2,146-vector run passed with zero mismatches on both hardware lane configurations.
That data-derived vector set is not included and cannot be reproduced from the bundled files.
The current public emulator and GHDL flow use the eight synthetic cases in
`hw/vectors/edge_cases.txt`.

## Fixed-point gamma constant

`formats.json` records `gamma_mult=4546`, `shift_t=30`, `t_frac=12`, and `d2_frac=22`.
For `gamma=0.004335`, `round(gamma * 2^20) = 4546`; the remaining scaling is handled by the
fixed-point shifts in the inference path. The current `_work/phase0_inventory.py` reports this
constant without reading or emitting participant-level files.

## Current release boundary

The source dataset remains present under its separate license. Participant-level tables, split
lists, predictions, test vectors and generated waveforms are excluded or ignored by Git.
Historical aggregate model results and limitations are documented in the root README and
`ml_project/reports/final_report.md`.
