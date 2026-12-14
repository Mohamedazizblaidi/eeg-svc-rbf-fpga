# 15. Finishing the Work With Small Free Tools

Vivado had to be removed, but two of the remaining tasks can still be finished with free,
open-source tools that need very little disk space.

## The two tools

| Tool | What it does here | How big |
|---|---|---|
| **GHDL** | A real VHDL simulator. Runs the bundled synthetic edge cases. | portable ZIP, ~100 MB extracted |
| **YoWASP Yosys** | A synthesis tool delivered as a small Python package. Gives synthesizability and rough resource counts. | ~7 MB wheel plus a small runtime |

No installer, no registry changes, no giant environment.

## One-time setup

1. **GHDL**: download the Windows standalone ZIP (mcode / mingw64) from
   https://github.com/ghdl/ghdl/releases/nightly
   Extract it to `<GHDL installation directory>`, add `<GHDL installation directory>/bin` to PATH, then test `ghdl --version`.
2. **Yosys**: `python -m pip install yowasp-yosys`, then test `yowasp-yosys -V`.

Full details are in `hw/verify/open_source/README.md`.

## Run the flow

```bat
cd "<repository-root>"
python hw\verify\open_source\ghdl_flow.py --step all
```

To see the commands without running anything:
```bat
python hw\verify\open_source\ghdl_flow.py --step all --dry-run
```

## What you get (actual results)

- The current public GHDL flow builds its numeric input from synthetic edge cases. Earlier
  2,146-vector participant-derived runs passed on both architectures; those inputs are not
  included or reproducible from this release.
- `hw/reports/open_source_resource_estimates.csv` — rough cell counts from GHDL + generic Yosys.
  For Architecture B: 2,090 cells in the top module (including debug logic), with 1,033 AND,
  2,840 MUX, 345 OR, 647 XOR cells and about 123 flip-flops. These are **generic estimates**,
  not FPGA LUT counts.

## What you must say about the numbers

> "These resource counts are estimates from open-source tools, not Vivado results. They include
> the debug ports and there is no timing or power data."

Do **not** call them validated hardware figures. The simulation result, however, is genuine HDL
verification and can be presented as such.

## Why this is safe for the PC

Both tools are extracted or pip-installed into ordinary folders. Nothing writes to system
directories, nothing runs at startup, and both can be deleted by removing one folder and running
`pip uninstall yowasp-yosys`. Total space is well under 200 MB.

Research flag only — never a diagnosis, not a medical device.
