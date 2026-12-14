# CognitiveNurture-Edge — Vivado GUI/TCL Workflow

**Research flag, never a diagnosis, not a medical device.**
The deployed model is the original subject-level SVC-RBF from `ml_project/`. No model or weights
were changed. This document replaces the failed PowerShell/Python command-line hardware harness
with a flow that runs **entirely from the Vivado TCL console** inside the Vivado GUI.

---

## 0. What changed

### Removed (obsolete command-line harness)
- `run_all.py`, `run_all.bat`, `run_all_hidden.vbs`
- `hw/python/` (runner, sim.py, compare.py, check_env, gen_smoke, sweep, pareto, stage1, …)
  — the verified golden model was preserved as `software_outputs/golden_reference.py`
- `hw/scripts/` (sim.py, check_env.bat, run_vivado.bat)
- `hw/logs/`, stale `hw/xsim.dir/`, `webtalk*`, `xvhdl/xelab/xsim` logs, debug TB and debug vectors
- Old STAGE logs were moved to `hw/reports/archive/` (kept only for traceability)

### Kept and used
- `Dataset/`, `dataset_assessment/`, `ml_project/`, `software_outputs/` (software source and aggregate reports)
- `hw/rtl/` (synthesizable VHDL-2008 core + generated `weights_pkg.vhd`)
- `hw/tb/` (self-checking testbenches, including the main vector-based one)
- `hw/vectors/` (synthetic edge cases, generated `tb_input.txt`, `.mem` files, `formats.json`)
- `hw/tcl/` — **new TCL flow**
- `hw/build/`, `hw/reports/`, `hw/figures/` — generated outputs

---

## 1. Prerequisites

1. Vivado **2018.2** installed; set `VIVADO_BIN` to its `bin` directory.
2. Python 3 with `numpy`, `pandas`, `matplotlib` on PATH (used **only** by `make_figures.py`,
   called automatically from TCL in step 4 — you never type a Python command).
3. Launch **Vivado GUI** (double-click the Vivado icon). No PowerShell/CMD is needed after this.

---

## 2. Open the TCL console

In Vivado: menu **Window → TCL Console** (bottom of the window).

Set the working directory (type into the TCL console, one line at a time):
```tcl
cd "<repository-root>"
```
Use forward slashes. Verify with `pwd`.

---

## 3. Run the complete flow

### Architecture B (default, N_LANES = 8)
```tcl
source hw/tcl/run_archB.tcl
```

### Architecture A (resource-minimal, N_LANES = 1)
```tcl
source hw/tcl/run_archA.tcl
```

### Custom configuration
```tcl
set N_LANES 4
set DO_SIM 1
set DO_BITSTREAM 0
source hw/tcl/run_all_vivado.tcl
```

The master script executes, in order:
| Script | What it does |
|---|---|
| `00_setup.tcl` | creates `hw/build/vivado_proj`, adds RTL/TB/XDC, sets VHDL-2008, top `svc_rbf_infer` |
| `01_simulate.tcl` | behavioral simulation of `tb_svc_rbf_infer`, checks `sim_status.txt` for `PASS` |
| `02_synthesize.tcl` | `synth_design`, writes utilization + timing reports and `synth_<N>.dcp` |
| `03_implement.tcl` | `opt_design → place_design → route_design`, writes utilization/timing/power/DRC/methodology and `impl_<N>.dcp` (bitstream only if `DO_BITSTREAM=1`) |
| `04_reports.tcl` | parses the real reports into `hardware_summary.csv` + `HARDWARE_REPORT.md`, calls `make_figures.py` |

Expected console output includes:
```
VIVADO-FLOW: ===== FULL VIVADO FLOW : N_LANES=8 =====
SIMULATION STATUS: PASS 8 0 0
VIVADO-FLOW: bit-exact simulation PASS over 8 synthetic vectors
VIVADO-FLOW: ===== FLOW COMPLETE : N_LANES=8 =====
```

**Bit-exactness gate:** if `sim_status.txt` does not start with `PASS`, the TCL script raises an
error and stops. Do not continue to synthesis until it passes.

---

## 4. Verify the software-equivalence artifacts

After the simulation step:
- `hw/build/sim_status.txt` — e.g. `PASS 8 0 0` (vectors, mismatches, framing errors)
- `hw/build/sim_out.txt` — one line per synthetic vector: `vecN <decision_q> <bit> <60 inputs>`
- Vivado simulation console messages: `VECTORS=... MISMATCHES=0 LATENCY_MIN/MEAN/MAX=...`

The Tcl flow rebuilds `tb_input.txt` from `hw/vectors/edge_cases.txt`. `PASS` means bit-exact
equivalence with the Python golden model on those bundled synthetic vectors. Historical
participant-derived vectors are not included.

---

## 5. Generate all figures

### 5.1 Automatic figures (no manual work)
`04_reports.tcl` calls `hw/tcl/make_figures.py`, which writes to `hw/figures/`:
- `hw_lut.png/.pdf` — LUTs vs N_LANES
- `hw_ff.png/.pdf` — flip-flops vs N_LANES
- `hw_bram36.png/.pdf` — BRAM36 vs N_LANES
- `hw_dsp.png/.pdf` — DSP48 vs N_LANES
- `hw_fmax.png/.pdf` — Fmax (from WNS) vs N_LANES, with 100 MHz target line
- `hw_power.png/.pdf` — total power vs N_LANES

These use **real parsed Vivado report values** from `hw/reports/hardware_summary.csv`.

### 5.2 Figures you capture from the Vivado GUI (hardware views)
Do these after the flow completes, with the implemented design open:

1. **Open the implemented design**
   In the TCL console: `open_checkpoint hw/build/impl_8.dcp`
   (use `impl_1.dcp` for Architecture A).

2. **Schematic figure**
   Flow Navigator → *RTL ANALYSIS → Open Elaborated Design → Schematic*.
   Zoom to fit (`F`), then **File → Export → Export as Image** or use Windows Snipping Tool.
   Save as `hw/figures/fig_schematic.png`.

3. **Device / floorplan figure**
   With implemented design open, click *Device* in the toolbar; zoom to the used resources.
   Save as `hw/figures/fig_device_view.png`.

4. **Utilization figure**
   *Reports → Report Utilization*; in the report window right-click the table → *Export* or
   screenshot the graphical utilization bars. Save as `hw/figures/fig_utilization.png`.

5. **Timing figure**
   *Reports → Timing → Report Timing Summary*; expand *Intra-Clock Paths* and screenshot the
   WNS/TNS table. Save as `hw/figures/fig_timing.png`.

6. **Power figure**
   *Reports → Report Power*; screenshot the power breakdown pie/table.
   Save as `hw/figures/fig_power.png`.

7. **Simulation waveform figure**
   Re-run step 3 with `DO_SIM 1`; when the waveform window opens, add signals
   `clk, rst, in_valid, in_ready, in_data, in_last, out_valid, out_decision_value, out_decision,
   dbg_state`, zoom around one vector, and screenshot.
   Save as `hw/figures/fig_waveform.png`.

### 5.3 Software/ML figures (already generated, not regenerated in Vivado)
Vivado cannot produce ML curves. These already exist from the software project:
- `ml_project/figures/` — EDA, feature importance, ROC/PR, calibration, model comparison
- `dataset_assessment/figures/` — dataset quality and readiness figures
- `hw/reports/sweep_results.json`, `hw/reports/pareto_table.md`, `hw/reports/EXPORT_REPORT.md` — derived-variant study

---

## 6. Architecture comparison (Pareto)

Run both architectures (steps 3), then inspect:
```tcl
# Print the comparison table in the TCL console
set fp [open "hw/reports/hardware_summary.csv" r]; puts [read $fp]; close $fp
```
The CSV has one row per `RUN` with LUT, FF, BRAM36/18, DSP, WNS/TNS/WHS, Fmax, power, DRC.
Use it to fill the Pareto discussion in your project report:
- **A (N_LANES=1)** — minimal DSP/LUT, ~38 µs per vector
- **B (N_LANES=8)** — more DSP/BRAM, ~7 µs per vector
- Choose based on the measured rows, not on estimates.

---

## 7. File map

```
hw/
├── rtl/            synthesizable VHDL-2008 (weights_pkg.vhd is generated)
├── tb/             self-checking testbenches
├── vectors/        golden test vectors, .mem ROMs, formats.json
├── tcl/            >>> ALL FLOW SCRIPTS <<<  (source from Vivado TCL console)
├── build/          Vivado project, .dcp checkpoints, sim_out.txt, sim_status.txt, bitstreams
├── reports/        utilization/timing/power/DRC/methodology, hardware_summary.csv, HARDWARE_REPORT.md
├── figures/        automatic PNG/PDF + your GUI screenshots
└── reports/archive/ previous STAGE logs (traceability only)
```

---

## 8. Troubleshooting

- **`can't read "ROOT": no such variable`** — you sourced a numbered script directly; source
  `run_all_vivado.tcl` / `run_archA.tcl` / `run_archB.tcl` instead (they source the common file).
- **Simulation fails with `SIMULATION FAILED: FAIL ...`** — inspect `hw/build/sim_status.txt` and
  the Vivado simulation message window; do not proceed to synthesis.
- **Bitstream requested but no XDC pins** — `core_ooc.xdc` has only `create_clock`. For a board
  bitstream, switch to `hw/tcl/board_basys3.xdc` and **verify its pin numbers against the official
  Digilent Basys 3 master XDC first**.
- **Figure generation warning** — check that `python` is on PATH inside Vivado; reports and CSV
  are still written, and you can capture the GUI screenshots from step 5.2.
- **Timing not met (WNS < 0)** — add pipeline registers in `hw/rtl/svc_rbf_infer.vhd` and re-run;
  never relax the 10 ns clock silently.

---

## 9. Reading the Vivado log to fix errors

Vivado writes a `vivado.log` (and `vivado.jou` journal) into the directory from which the GUI was
launched, and often another copy inside the project directory. **Launch Vivado from this workspace
root** so the log lands here.

After any failed step, in the Vivado TCL console:
```tcl
source hw/tcl/read_log.tcl
```
This scans:
- `./vivado.log`, `./vivado.jou`
- `hw/build/vivado_proj_L8/vivado.log`, `hw/build/vivado_proj_L1/vivado.log` (lane-specific project dirs)
- `hw/build/vivado.log`, `hw/reports/synthesis.log`, `hw/reports/implementation.log`

It prints every `ERROR / CRITICAL WARNING / FAILED / FATAL` line with two lines of context and
writes the full list to `hw/reports/vivado_log_issues.txt`. Paste that file back for debugging.

Useful TCL one-liners for direct inspection:
```tcl
set fp [open "vivado.log" r]; set t [read $fp]; close $fp
regexp -all -inline -nocase {ERROR:.*} $t
```
If no log is found yet, the flow has not been run — source `hw/tcl/run_archB.tcl` first.

## 10. Limitations

- Hardware accepts a **subject-level 60-feature vector**; extraction of the 380 software features
  stays on the host. This is a stated limitation of the prototype.
- Inference on the board from raw EEG is **not** implemented by this core.
- No external validation cohort; the 19 test subjects give wide confidence intervals.
- All outputs are research flags, **never a diagnosis and not a medical device**.
