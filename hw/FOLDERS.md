# `hw` Folder Guide

**Research flag, never a diagnosis, not a medical device.**

This directory contains the **hardware (FPGA/RTL) side** of an EEG-based ADHD
classification research project. It implements a **fixed-point SVC-RBF
(Support Vector Classifier with Radial Basis Function kernel) inference core**
in synthesizable VHDL, together with the testbenches, exported model data,
scripts, simulations, and reports that support it.

- Trained model: `ml_project/models/best_model/model.joblib` (SVC-RBF, C=31.43,
  gamma=0.004335281795, 60 support vectors, probability=True).
- Input to hardware: one subject-level vector of **60 selected features**
  (the 380 → 60 feature extraction stays in software on the host).
- Output: a 48-bit decision value plus a decision bit (`decision > t*`).
- Architecture B (chosen) uses `N_LANES=8`: ~723 cycles / 7.23 µs at 100 MHz;
  Architecture A (`N_LANES=1`) takes ~3843 cycles / 38.43 µs.

Top-level folders: `build`, `figures`, `reports`, `rtl`, `tb`, `tcl`, `vectors`, `verify`.

---

## 1. `rtl/` — Synthesizable VHDL source (the design itself)

The actual hardware design. VHDL-2008, no floating point in the inference path;
all arithmetic is fixed-point with declared bit widths, arithmetic floor
shifts, rounding, and two's-complement saturation.

| File | Role |
|---|---|
| `svc_rbf_infer.vhd` | Top of the streaming SVC-RBF inference core. FSM: IDLE → LOAD (60 cycles) → SCALE → per-support-vector distance/kernel/accumulate → FINISH. Generic `N_LANES` chooses architecture A/B; exposes debug ports (`dbg_state`, `dbg_s2`, `dbg_t`, `dbg_kq`, `dbg_acc`, etc.). |
| `scaler_stage.vhd` | Feature scaling stage: `(raw − mean) × inv_scale` using exported Q10.14 mean and Q12.12 inverse-scale constants. |
| `sq_dist_mac.vhd` | Squared-distance multiply-accumulate (RBF `‖x − sv‖²`) with parallel lanes. |
| `exp_lut.vhd` | Exponential kernel via a 2049-entry Q0.16 LUT with linear interpolation; saturates to 0 beyond `t = 15.99`. |
| `coef_mac.vhd` | Multiplies kernel value by dual coefficient (`dual_i`) and accumulates into the 48-bit decision accumulator. |
| `controller.vhd` | Control FSM / sequencing for the datapath. |
| `top_uart.vhd` | Optional board wrapper: 115200 8N1 UART. Host sends `0xA5` + 60×3 bytes Q10.14 + XOR checksum; FPGA returns status, 6-byte decision value, decision bit, 4-byte cycle counter, checksum. Drives LEDs for decision/busy. |
| `weights_pkg.vhd` | Package of constants: 60 features / 60 SVs, LUT depth 2049, bit widths, shifts, `GAMMA_MULT=4546`, `THRESHOLD_Q_G=-814237`, `INTERCEPT_Q_G=-30735621`, plus the weight/dual/mean/inv-scale tables. |

## 2. `tb/` — VHDL testbenches

Testbenches that exercise the RTL, from unit-level checks to synthetic edge-case runs.

| File | Role |
|---|---|
| `tb_svc_rbf_infer.vhd` | Top-level core testbench — the main full-vector simulation target. |
| `tb_scaler_stage.vhd`, `tb_scaler_unit.vhd` | Scaling-stage checks. |
| `tb_sq_dist_mac.vhd` | Squared-distance MAC checks. |
| `tb_exp_lut.vhd`, `tb_exp_lut_unit.vhd` | Exponential LUT checks (including interpolation). |
| `tb_coef_mac.vhd` | Coefficient MAC checks. |
| `tb_debug_datapath.vhd` | Debug/internal signal visibility checks. |
| `tb_smoke.vhd` | Quick smoke test; uses `smoke_consts_pkg.vhd`. |
| `tb_stress.vhd` | Stress / edge-case testbench. |
| `smoke_consts_pkg.vhd` | Shared constants for the smoke test. |

## 3. `vectors/` — Exported golden model data and test vectors

The bridge between the software model and the hardware. Model constants, including transformed
support vectors, are retained for the runnable hardware model. Public test inputs are synthetic;
explicit participant-derived vectors are generated locally only.

| File / folder | Role |
|---|---|
| `formats.json` | Authoritative fixed-point spec: bit widths, fractional bits, shifts (`shift_scaled=15`, `shift_t=30`), LUT depth 2049, Q formats, rounding/saturation rules, train-only value ranges, and the note that scaler folding is deliberately **NOT** folded. |
| `sv.mem` | 60 support vectors (Q4.11), 7200 bytes total. |
| `dual.mem` | 60 dual coefficients (Q8.8), 120 bytes. |
| `mean.mem`, `inv_scale.mem` | Per-feature means (Q10.14) and inverse scales (Q12.12), 180 bytes each. |
| `exp_lut.mem` | Exponential lookup table, 2049 entries (17-bit Q0.16), 4355 bytes. |
| `dual.mem` | Dual coefficients (see above). |
| `weights_pkg.vhd` | RTL-side copy of the weights package used for ROM inference. |
| `edge_cases.txt` | Eight synthetic golden vectors for the public emulator and testbench. |
| `test_vectors.txt` | Local-only output of `verify/export_test_vectors.py`; includes participant-derived values and is ignored by Git. |
| `tb_input.txt` | Generated locally from `edge_cases.txt` for simulator input; ignored by Git. |
| `fp64_reference_outputs.csv` | Participant-derived reference outputs; not distributed. |
| `sv_scaled.npy`, `dual.npy` | NumPy copies of the support vectors and duals for the Python verification flow. |
| `debug/` | Contains `first20_kernel_debug.txt` — per-kernel debug dump for the first 20 support vectors. |

## 4. `verify/` — Software verification / bit-exact model

Python tooling that mirrors and validates the RTL without needing a board.

| File / folder | Role |
|---|---|
| `rtl_emulator.py` | Operation-by-operation Python emulator of the synthesizable VHDL datapath, checked against synthetic edge cases. |
| `export_test_vectors.py` | Regenerates ignored participant-level vectors from locally generated subject features. |
| `predict.py` | Produces predictions from the bit-exact hardware model. Accepts labeled or unlabeled vector files; writes CSV. |
| `rtl_audit.py` | Static audit/checks of RTL source for correctness and consistency. |
| `open_source/` | Open-source verification flow using **GHDL + YoWASP Yosys** (no Vivado needed): `ghdl_flow.py` simulates synthetic edge cases and estimates synthesizability/resources; `README.md` gives install/run instructions and honest limits (estimates only, no timing/power). |
| `__pycache__/` | Python bytecode cache. |

## 5. `tcl/` — Vivado TCL scripts, constraints, and helper scripts

Automation for building, simulating, synthesizing, implementing, and
reporting the design in Xilinx Vivado (2018.2-compatible).

| File | Role |
|---|---|
| `vivado_common.tcl` | Shared settings/paths (project location, part, source directories) sourced by the other scripts. |
| `00_setup.tcl` | Create/refresh the Vivado project (`adhd_svc`), add RTL + testbenches, enable VHDL-2008, add core-only XDC, set top to `svc_rbf_infer`. |
| `01_simulate.tcl` | Run simulation in Vivado. |
| `02_synthesize.tcl` | Run synthesis. |
| `03_implement.tcl` | Run implementation. |
| `04_reports.tcl` | Generate/extract reports (LUT/FF/BRAM/DSP/timing/power). |
| `run_all_vivado.tcl` | Driver that runs the full flow. |
| `run_archA.tcl`, `run_archB.tcl` | Architecture A (`N_LANES=1`) and B (`N_LANES=8`) runs. |
| `run_debug.tcl`, `run_exp_test.tcl`, `run_scaler_test.tcl` | Focused runs for debug datapath, exp LUT, and scaler. |
| `core_ooc.xdc` | Core-only constraints (no pins) for clean core resource numbers. |
| `board_basys3.xdc` | Basys3 board pin constraints for the optional UART wrapper (`top_uart`). |
| `rebuild_vectors.tcl` | Regenerate/refresh vector files in the Vivado flow. |
| `read_log.tcl` | Helper to read simulation logs. |
| `make_figures.py` | Python script that generates figures into `figures/`. |

## 6. `reports/` — Numerical results, fidelity metrics, and stage reports

Documents what was measured and how faithful the hardware is to software.

| File / folder | Role |
|---|---|
| `EXPORT_REPORT.md` | Historical aggregate export and evaluation results; participant-level vectors and results are not included. |
| `hardware_predictions.csv` | Ignored local output; do not commit participant-derived predictions. |
| `sweep_results.json`, `sweep_summary.csv` | Design-space sweeps: feature-count sweep, SV-pruning sweep, and bit-width/LUT sweeps with AUROC deltas and decision error. |
| `archive/` | Historical stage reports: `STAGE_0.md`, `STAGE_1.md`, `STAGE_2.md`, `STAGE_3.md`, `STAGE_4.md`, `STAGE_5.md`, `STAGE_E.md`. Stage 2 documents the RTL design choices (architecture A vs B trade-off, block diagram) and the LUT 17-bit width fix. |

## 7. `build/` — Generated build/simulation artifacts (scratch output)

All tool-generated files. Safe to regenerate; not hand-authored source.

| Entry | Role |
|---|---|
| `ghdl/` | Open-source flow outputs: `tb_ghdl_top.vhd`, `tb_dbg_wrapper.vhd`, GHDL analyze/run logs (`dbg_analyze.log`, `dbg_run.log`, `dbg_wrapper_analyze.log`), `work-obj08.cf` library file. |
| `vivado_proj/` | Main Vivado project (`adhd_svc.xpr`) with `.cache`, `.hw`, `.ip_user_files`, `.sim` subfolders. |
| `vivado_proj_L8/` | Vivado project for the 8-lane (architecture B) variant, same subfolder structure. |
| `vivado_dbg/` | Vivado project (`adhd_dbg.xpr`) for the debug datapath. |
| `vivado_scaler/` | Vivado project (`adhd_scaler.xpr`) for the scaler test. |
| `vivado_explut/` | Vivado project (`adhd_explut.xpr`) for the exp-LUT test. |
| `af_test/` | Additional Vivado test project (`af_test.xpr`). |
| `dbg_work/` | GHDL working library artifacts (`.vdb`, `.rlx`) for debug components. |
| `xsim.dir/` | Vivado XSim compiled simulation snapshots (`dbg_lut/`, `work/`). |
| `dbg_lut.vhd` | Small ad-hoc debug testbench for the exp LUT. |
| `verify_setup.tcl`, `test_addfiles.tcl`, `webtalk.*` | Vivado/Tcl session journals and logs; `.backup.*` are timestamped backups of `verify_setup`. |
| `sim_out.txt`, `sim_status.txt`, `sim_out_ghdl_L8.txt`, `sim_status_ghdl_L8.txt` | Local simulation stdout and pass/fail status. |
| `xelab.log`, `xvhdl.log`, `xsim.log`, `xsim.jou`, `webtalk.log`, etc. | Vivado elaboration/compile/simulation logs. |

## 8. `figures/` — Generated figures (currently empty)

Intended output directory for diagrams/plots produced by
`tcl/make_figures.py` (block diagrams, latency/resource comparisons, etc.).
It is presently empty.

---

### Quick navigation

- **To understand the design** → `rtl/` (start with `svc_rbf_infer.vhd`, `weights_pkg.vhd`).
- **To verify correctness** → `verify/` and `tb/`.
- **To see the numbers** → `reports/EXPORT_REPORT.md` and `reports/archive/`.
- **To regenerate/rebuild** → `tcl/` scripts; outputs land in `build/`.
- **Model data / bit formats** → `vectors/formats.json` and `vectors/*.mem`.
