# STAGE 4 — Vivado batch flow (BLOCKED: no command execution)

**Research flag, never a diagnosis, not a medical device.**

## Execution status — BLOCKED

Command execution remains unavailable in this environment (`pwsh.exe` spawn fails with
`Access is denied (os error 5)` for both the shell and terminal tools). Therefore **no Vivado
tool was invoked, no report was generated, and no utilization/timing/power number is reported**.
All numbers in the benchmark.csv will come only from real reports once the flow is run.

## Files written

- `hw/tcl/build.tcl` — parameterized by `-tclargs KEY=VALUE` or environment variables:
  `TOP, PART, CLK_NS, N_LANES, DATA_W, SV_W, LUT_DEPTH, ROM_STYLE, INTERPOLATE, RUN_TAG,
  BITSTREAM, MODE`. Flow: `read_vhdl -vhdl2008` → `read_xdc` → `synth_design` → `opt_design` →
  `place_design` → `route_design` → `write_checkpoint`. Writes `utilization.rpt`,
  `timing_summary.rpt`, `power.rpt`, `drc.rpt`, `methodology.rpt`, `project_recreate.tcl` and the
  `.dcp` into `hw/build/<RUN_TAG>/`. Bitstream is written **only** when `BITSTREAM=1`.
- `hw/tcl/core_ooc.xdc` — `create_clock` only, no pins.
- `hw/tcl/board_basys3.xdc` — 100 MHz clock, UART, reset button, two LEDs. **The pin numbers
  follow commonly published Basys 3 assignments and are NOT verified** — they must be checked
  against the official Digilent master XDC before any bitstream is used. No pin/DDR numbers were
  invented as measurements.
- `hw/python/parse_reports.py` — parses the real reports for LUT, FF, BRAM36, BRAM18, DSP,
  WNS/TNS/WHS, Fmax estimate from WNS, total/dynamic/static power, DRC violations and methodology
  critical warnings; appends one row per run to `hw/reports/benchmark.csv` with all generics and
  `RUN_TAG`. Unparseable fields are left empty rather than guessed.
- `hw/scripts/run_vivado.bat` — one command: `"%VIVADO_BAT%" -mode batch -source hw\tcl\build.tcl
  -tclargs ... -log ... -journal ...`, then calls `parse_reports.py`. `VIVADO_BAT` must point at
  the real `vivado.bat` (the path in the brief was a placeholder).

## Two implementation modes — which is used where

| Mode | XDC | Used for |
|---|---|---|
| `MODE=ooc` (default) | `core_ooc.xdc` | **Core-only** clean LUT/FF/BRAM/DSP, WNS/TNS/WHS and power numbers. No I/O pin artifacts; this is the mode used for architecture A vs B comparison in `benchmark.csv`. |
| `MODE=board` | `board_basys3.xdc` | Board-constrained implementation with real pins (UART/reset/LEDs). Used only when validating the optional `top_uart` wrapper on hardware; its numbers include I/O and are not comparable to OOC core numbers. |

Both are reported separately in `benchmark.csv` via the `MODE` column; they must never be mixed.

## Required runs (not yet executed)

1. Architecture A: `N_LANES=1`, `MODE=ooc`, `RUN_TAG=A_L1_ooc`
2. Architecture B: `N_LANES=8`, `MODE=ooc`, `RUN_TAG=B_L8_ooc`
3. Optional board wrapper: `TOP=top_uart`, `MODE=board`, `RUN_TAG=uart_board` (pins must be verified)

Then:
```
python hw/python/parse_reports.py A_L1_ooc ooc svc_rbf_infer xc7a35tcpg236-1 10.000 1 24 16 2049 block true
python hw/python/parse_reports.py B_L8_ooc ooc svc_rbf_infer xc7a35tcpg236-1 10.000 8 24 16 2049 block true
```

## Timing / critical-warning confirmation

**Not performed.** No `timing_summary.rpt`, `drc.rpt` or `methodology.rpt` exists yet, so timing
closure at 100 MHz and absence of critical warnings cannot be confirmed. If a run shows WNS < 0,
the RTL must be pipelined (per the Stage 2 architecture) and re-run — the clock must not be
relaxed silently.

## Open issues

1. Restore command execution or run the batch files manually on a machine with Vivado installed.
2. Verify the Basys 3 pin assignments in `board_basys3.xdc` against the official master XDC.
3. Run the two OOC builds, parse the reports, and document the measured rows.
4. If timing fails, add pipeline registers and re-run; record the root cause in this file.
