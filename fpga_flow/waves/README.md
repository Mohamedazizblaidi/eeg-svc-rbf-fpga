# Phase 5 waveforms

Research flag only. Never a diagnosis, not a medical device.

Only the synthetic all-zero trace is included. Other generated traces were removed because they
were produced from participant-derived or model-derived vector files. Regenerate waveforms only
after `tb_extra/generate_sets.py` creates the deterministic synthetic inputs.

| File | Vectors | Lanes | Status |
|---|---:|---:|---|
| edge_allzero_B_L8.fst | 1 | 8 | PASS |

Open from Windows with `fpga_flow\waves\open_wave.cmd` (opens `edge_allzero_B_L8.fst`), or
`bash fpga_flow/open_wave.sh <path>`. Useful signals: `clk`, `rst`, `in_valid`,
`in_ready`, `in_data`, `out_valid`, `out_decision_value`, `out_decision`,
`dbg_state`. These are simulation artifacts, not hardware evidence.
