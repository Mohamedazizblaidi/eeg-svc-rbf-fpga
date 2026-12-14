# Open-Source Flow (GHDL + YoWASP Yosys)

This folder completes the two tasks that Vivado could not finish, using free tools with a small
storage footprint.

| Task | Tool | Result |
|---|---|---|
| Synthetic edge-case HDL simulation | GHDL | Real VHDL simulation of the final RTL |
| Synthesizability + rough resources | GHDL `--synth` + Yosys | Generic/Xilinx-mapped estimate, clearly labeled |

**Safety for your PC:** no installer, no registry changes, no large environment.
- GHDL: portable ZIP, extract to a folder, add `bin` to PATH (about 100 MB extracted).
- Yosys: `pip install yowasp-yosys` — the wheel is about 7 MB plus a small runtime.
- Total installed size: comfortably under 200 MB (Vivado is tens of GB).

---

## Install (one time)

### 1. GHDL

1. Open https://github.com/ghdl/ghdl/releases/nightly
2. Download exactly:
   **`GHDL - v7.0.0-dev - Windows (x86-64, UCRT64, standalone) - mcode backend`** (22.7 MB)
   SHA256: `966e7c6096ffada4310ed766baf43012401239095aac1e2180bc9cc07efbe22a`
   Do not pick the Ubuntu/macOS builds, the MSYS2 packages, or the gcc/llvm backends.
3. Extract it to any directory you prefer.
4. Add its `bin` directory to your PATH, or pass the executable path to the flow script.
5. Test:
   ```bat
   ghdl --version
   ```
   You should see a 7.x / 1.x version. VHDL-2008 is supported with `--std=08`.

### 2. Yosys (low-storage pip build)

```bat
python -m pip install yowasp-yosys
yowasp-yosys -V
```

That is a WebAssembly build of Yosys distributed on PyPI — no native toolchain needed.

---

## Run the flow

From the project root:

```bat
python hw\verify\open_source\ghdl_flow.py --step all
```

Or run the two steps separately:

```bat
python hw\verify\open_source\ghdl_flow.py --step sim --lanes 8
python hw\verify\open_source\ghdl_flow.py --step sim --lanes 1
python hw\verify\open_source\ghdl_flow.py --step synth --lanes 8
python hw\verify\open_source\ghdl_flow.py --step synth --lanes 1
```

If GHDL is not on PATH:
```bat
python hw\verify\open_source\ghdl_flow.py --step all --ghdl "<path-to-ghdl.exe>"
```

To see exactly what would run without executing anything:
```bat
python hw\verify\open_source\ghdl_flow.py --step all --dry-run
```

---

## Outputs

| File | Meaning |
|---|---|
| `hw/build/ghdl/sim_status_ghdl_L8.txt` | `PASS ... 0 0` if the eight bundled synthetic vectors match |
| `hw/build/ghdl/sim_out_ghdl_L8.txt` | one result line per synthetic vector |
| `hw/build/ghdl/netlist_ghdl_L8.v` | Verilog netlist produced by GHDL synthesis |
| `hw/reports/yosys_stat_L8.txt` | raw Yosys `stat` output |
| `hw/reports/open_source_resource_estimates.csv` | parsed cell counts, honestly labeled |

---

## Honest limits (important)

- These resource numbers come from **GHDL's experimental synthesis kernel** and **Yosys**, not
  from Vivado. They are estimates, not vendor implementation results.
- The synthesis includes the debug ports on `svc_rbf_infer`, so counts are slightly inflated.
- No timing, Fmax, or power figures are produced. Do not invent them.
- The current simulation runs only bundled synthetic edge cases. Historical full participant-level
  simulations are documented separately; those inputs are not included in this release.

Research flag only — never a diagnosis, not a medical device.
