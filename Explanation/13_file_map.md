# 13. Where Everything Lives

## Folder map

```
EEG ADHD/
├── EXPLAIN_TOMORROW/      <-- YOU ARE HERE (simple explanations)
├── Dataset/               original EEG CSV (untouched)
├── dataset_assessment/    data-quality and readiness reports
├── ml_project/            ML source, final model, aggregate reports and plots
├── software_outputs/      deployed model exports + golden_reference.py
├── hw/
│   ├── rtl/               the VHDL hardware design (8 files)
│   ├── tb/                testbenches
│   ├── vectors/           synthetic edge cases, .mem ROM files, formats.json
│   ├── tcl/               Vivado scripts (source these from GUI TCL console)
│   ├── verify/            Python checks that need no Vivado
│   ├── build/             generated Vivado projects / simulation outputs
│   ├── reports/           ignored local predictions (and aggregate hardware reports)
│   └── figures/           generated figures (hardware figures not produced)
├── asic/                  ASIC design package built on the verified RTL
│   ├── ASIC_DESIGN_SPEC.md    ASIC architecture, memories, DFT, physical flow, limits
│   ├── rtl/                   clean ASIC top wrapper (no UART/debug taps)
│   ├── constraints/           timing constraints template (10 ns clock)
│   └── flow/                  Yosys scripts + OpenLane 2 / SKY130 setup to GDSII
├── HARDWARE_VERIFICATION.md   formal, honest verification record
└── VIVADO_WORKFLOW.md         how to run the flow if a VHDL tool is available
```

## The one file that explains the formal status

`HARDWARE_VERIFICATION.md` — read this if someone wants evidence rather than a simple story.

## Commands that work without Vivado

Open a normal terminal in the project folder and run:

```bat
python hw\verify\rtl_audit.py
python hw\verify\rtl_emulator.py
python hw\verify\predict.py
```

| Command | What it prints |
|---|---|
| `rtl_audit.py` | checks VHDL port wiring — expect `PASS` |
| `rtl_emulator.py` | checks hardware arithmetic on 8 bundled synthetic cases — expect `PASS` |
| `predict.py` | writes `hw\reports\hardware_predictions.csv` |

These need only Python 3 standard library.

## Commands for the Vivado flow (only if a tool is available again)

From the Vivado GUI TCL console:

```tcl
cd "<repository-root>"
source hw/tcl/run_archB.tcl    ;# N_LANES = 8, fast version
source hw/tcl/run_archA.tcl    ;# N_LANES = 1, small version
```

Important: these scripts stop automatically if the simulation check fails, so they cannot produce
hardware numbers from a broken design.

## Key files by purpose

| I want to... | Open |
|---|---|
| see the golden model | `software_outputs/golden_reference.py` |
| see the model settings | `software_outputs/formats.json`, `decision_rule.json` |
| see all trained numbers | `hw/rtl/weights_pkg.vhd` (or `hw/vectors/*.mem`) |
| see synthetic verification cases | `hw/vectors/edge_cases.txt` |
| see the top-level hardware | `hw/rtl/svc_rbf_infer.vhd` |
| see the state machine | `hw/rtl/controller.vhd` |
| see the exponential table | `hw/rtl/exp_lut.vhd` |
| see the ASIC design plan | `asic/ASIC_DESIGN_SPEC.md` |
| see how to reach GDSII | `asic/flow/OPENLANE_SETUP.md` |
| see the two bug fixes | `EXPLAIN_TOMORROW/07_bugs_found.md` |
| see measured ML results | `ml_project/reports/final_report.md` |

Research flag only — never a diagnosis, not a medical device.
