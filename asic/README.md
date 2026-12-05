# ASIC implementation package — EEG ADHD SVC-RBF accelerator

**Research flag, never a diagnosis, not a medical device.**

This folder turns the already-verified VHDL accelerator in `../hw/` into an
ASIC-oriented design. It does **not** replace or modify the existing RTL; it
adds the ASIC-facing wrapper, constraints, synthesis scripts, and the
physical-design/tape-out plan.

## What is already proven (from `../hw/`)

| Item | Evidence |
|---|---|
| SVC-RBF classifier, 60 features, 60 support vectors, fixed-point only | `../software_outputs/EXPORT_REPORT.md` |
| Bit-exact RTL vs golden model on 2,146 vectors | `../HARDWARE_VERIFICATION.md`, `../hw/build/ghdl/sim_status_ghdl_L8.txt` |
| Synthesizable VHDL-2008 core, 7 entities, 0 port-map errors | `../hw/verify/rtl_audit.py` |
| Generic Yosys synthesizability + rough cell counts | `../hw/reports/open_source_resource_estimates.csv` |
| Architecture B (`N_LANES=8`): 723 cycles/vector, 7.23 µs @ 100 MHz target | `../EXPLAIN_TOMORROW/06_two_architectures.md` |

## Contents

| Path | Purpose |
|---|---|
| `ASIC_DESIGN_SPEC.md` | The ASIC design specification: architecture, memories, clocks, reset, DFT, IO, physical flow, verification, risks, honest limits. |
| `rtl/adhd_svc_asic.vhd` | Clean ASIC top wrapper: functional ports only, `DEBUG_TAPS => false`, no UART, no board-specific logic. |
| `constraints/adhd_svc.sdc` | Timing-constraint template (10 ns clock, I/O delays, debug false paths). |
| `flow/synth_generic.ys` | Yosys script: GHDL netlist → generic gate-level netlist + `stat`. |
| `flow/synth_sky130.ys` | Yosys script: same netlist mapped to a SKY130 Liberty library (needs PDK). |
| `flow/run_yosys.py` | Driver for both flows using the installed `yowasp-yosys`; writes the exact script and log into `reports/`. |
| `flow/openlane2_config.json` | OpenLane 2 config template for SKY130A. |
| `flow/OPENLANE_SETUP.md` | WSL2 + OpenLane 2 + SKY130 setup and the path to GDSII/tape-out. |
| `reports/` | Outputs from synthesis runs (created when you run the scripts). |

## Quick start (no PDK needed — works with the tools already installed)

```bat
cd "C:\Users\ACER\Downloads\EEG ADHD"
python asic\flow\run_yosys.py --mode generic
```

This reads the existing GHDL-generated Verilog netlist
`hw/build/ghdl/netlist_L8.v`, runs Yosys, and writes:

- `asic/build/svc_rbf_infer_generic.v` — generic gate-level netlist
- `asic/build/svc_rbf_infer_generic.json` — JSON netlist
- `asic/reports/yosys_generic.log` — full tool log including `stat`

## What cannot be claimed yet

- **No area, timing, or power sign-off numbers exist.** The generic Yosys
  numbers are estimates, not SKY130 implementation results.
- The 100 MHz / 7.23 µs figures are **analytical FSM targets**, not measured
  post-layout timing.
- Full GDSII requires a PDK and a physical-design flow (OpenLane 2 / OpenROAD)
  running under WSL2 or Linux; see `flow/OPENLANE_SETUP.md`.
- The 380 → 60 feature extraction stays in software on the host. This ASIC
  accelerates subject-level inference only.
