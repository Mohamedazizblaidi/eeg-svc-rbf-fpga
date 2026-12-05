# ASIC design specification — EEG ADHD SVC-RBF inference core

**Research flag, never a diagnosis, not a medical device.**

## 1. Purpose and scope

This document defines how the existing, fully verified fixed-point SVC-RBF
inference core (`../hw/rtl/`) is turned into an application-specific integrated
circuit (ASIC). It covers the design choices that are specific to silicon
(memories, pads, clocks, reset, DFT, physical design, sign-off) and states
clearly which numbers are known and which are still unknown.

The ASIC implements **subject-level inference only**: one vector of 60 selected
features in, one 48-bit decision value plus a decision bit out. The 380 → 60
feature extraction remains in software on the host, exactly as in the current
project.

## 2. Starting point — what is already true

| Property | Value / evidence |
|---|---|
| Model | SVC-RBF, C=31.43, gamma=0.004335281795, 60 support vectors (33 Control / 27 ADHD), `probability=True` |
| Input | 60 selected features, raw Q10.14 (24-bit signed) |
| Output | 48-bit decision value (Q8.24) + decision bit (`value > threshold`, `t* = -0.048532334`) |
| Arithmetic | Integer only: scaler → squared distance → exp LUT → coefficient MAC → accumulator |
| Core | `svc_rbf_infer.vhd`, generic `N_LANES`; Architecture B = 8 lanes, 723 cycles/vector |
| Verification | 2,146 golden vectors, 0 mismatches in GHDL simulation and Python RTL emulation |
| Synthesis evidence | GHDL `--synth` + YoWASP Yosys: 2,090 generic cells (includes debug logic) — estimate only |
| No vendor results | Vivado synthesis/implementation never completed; no LUT/FF/timing/power figures exist |

The ASIC work therefore starts from a **functionally correct, synthesizable
RTL**, not from an unproven model.

## 3. ASIC target definition

| Parameter | Chosen target | Status |
|---|---|---|
| Process | SkyWater SKY130A, 130 nm, 1.8 V core | Open PDK; realistic for a first research ASIC/MPW |
| Standard-cell library | `sky130_fd_sc_hd` (high density) | Default in OpenLane 2 |
| Optional IO library | `sky130_fd_sc_hvl` + `sky130_fd_io` pads | Only if 3.3 V IO or ESD pads are required |
| Metal stack | 7 metal layers (sky130A default) | PDK default |
| Clock | Single domain, 100 MHz target (10 ns period) | Analytical target; **no timing sign-off yet** |
| Reset | Synchronous, active-high `rst` at the core | As implemented in RTL; can be made active-low at the pad with an inverter |
| Area | Unknown until synthesis + place-and-route | Do not quote a number |
| Power | Unknown; no power analysis performed | Do not quote a number |
| Latency target | 7.23 µs/vector (Architecture B @ 100 MHz) | From analytical cycle count only |
| Manufacture | MPW shuttle (e.g. Efabless/Google SKY130 shuttle) | No tape-out booked |

Why SKY130: it is open-source, has a mature OpenLane 2 / OpenROAD flow, and
has public MPW shuttle access. A commercial node would require NDAs, paid IP
licences, and vendor tools; nothing in this project requires that for a first
silicon demonstration.

## 4. ASIC architecture

### 4.1 Top-level wrapper

Use `rtl/adhd_svc_asic.vhd` as the ASIC top. It:

- instantiates `svc_rbf_infer` with `N_LANES = 8` (Architecture B) and
  `DEBUG_TAPS => false`, so the debug min/max logic is removed by synthesis;
- exposes only functional ports — no debug taps, no UART, no Basys3 LEDs;
- keeps the streaming handshake (`in_valid` / `in_ready` / `in_last`) so a
  host, an on-chip DMA, or a testbench can drive it identically to the VHDL
  testbench already in `../hw/tb/`.

The FPGA-only `top_uart.vhd` is deliberately **not** part of the ASIC top. A
UART is unnecessary on silicon and would add area; if a serial debug link is
wanted later it should be added as a clearly optional macro.

### 4.2 Ports

| Port | Width | Direction | Description |
|---|---:|---|---|
| `clk` | 1 | in | Core clock, target 100 MHz |
| `rst` | 1 | in | Synchronous reset, active high |
| `in_valid` | 1 | in | Input feature valid |
| `in_ready` | 1 | out | Core ready to accept a feature |
| `in_data` | 24 | in | Raw feature, signed Q10.14 |
| `in_last` | 1 | in | Last feature of the 60-feature vector |
| `out_valid` | 1 | out | Decision output valid |
| `out_decision_value` | 48 | out | Signed decision value, Q8.24 |
| `out_decision` | 1 | out | `1` = ADHD-side of threshold |
| `busy` | 1 | out | Core busy |
| `error_partial` | 1 | out | Framing/partial-vector error flag |

### 4.3 On-chip memories

The design contains four constant tables. Total fixed data is about 12 kB
(reported as 12,051 bytes in `../software_outputs/EXPORT_REPORT.md`).

| Table | Size | Current RTL implementation | ASIC implementation plan |
|---|---:|---|---|
| Support vectors `SV_Q` | 60 × 60 × 16 bit = 7,200 B | Constant array → inferred ROM | First pass: inferred ROM; second pass: SKY130 SRAM/mask ROM macro |
| Exponential LUT | 2,049 × 17 bit ≈ 4,355 B | Constant array → inferred ROM | Same; interpolation logic stays in flops/LUT |
| Mean | 60 × 24 bit = 180 B | Constant array | Small inferred ROM or constant logic |
| Inverse scale | 60 × 24 bit = 180 B | Constant array | Small inferred ROM or constant logic |
| Dual coefficients | 60 × 16 bit = 120 B | Constant array | Small inferred ROM or constant logic |

**Important ASIC consequence:** a large constant array inferred from HDL may
synthesise to thousands of flip-flops and MUXes, which is expensive in area and
power. For a real tape-out, replace the SV ROM and exp LUT with SKY130 memory
macros (`sky130_sram_1kbyte_1rw1r_32x256_8` or the SRAM macro generator output)
and keep the address/rounding logic around them. This is a physical-design
task, not an algorithmic change, and must be followed by a gate-level
equivalence check against the golden vectors. The first pass can keep inferred
ROMs to minimise risk; the area penalty is acceptable for a research shard.

### 4.4 Datapath and parallelism

- Architecture B (`N_LANES = 8`) is the default: 8 squared-distance lanes work
  on 8 features of a support vector in parallel; `G = ceil(60/8) = 8` groups.
- Architecture A (`N_LANES = 1`) remains available as an area/low-power
  alternative; it is 60 features per group and ~5× slower. Both produce the
  identical bit-exact result because integer addition is grouping-invariant.
- All arithmetic widths come from `../hw/vectors/formats.json`: 24-bit raw,
  16-bit scaled/SV, 40-bit squared distance, 17-bit exponent argument, 17-bit
  kernel, 48-bit accumulator. Do not change these without re-running the full
  golden-vector suite.

### 4.5 Clocks and reset

- One clock domain. No on-chip PLL in the first pass; the host/board supplies
  the clock through a clock pad.
- Single synchronous active-high reset, as in the RTL. Add a reset synchroniser
  (two flip-flops) at the pad boundary to avoid release metastability.
- Optional clock gating for the eight lanes when the FSM is not in
  `SV_LOOP`, using integrated clock-gating cells from the SKY130 library.
  This is a power optimisation, not required for correctness, and must be
  verified with gate-level simulation.
- `constraints/adhd_svc.sdc` defines the 10 ns clock and I/O delays.

### 4.6 DFT and testability

Recommended (not yet implemented) for real silicon:

- **Scan insertion**: stitch registers into scan chains; use the SKY130
  library's scan cells. At minimum, the datapath registers and FSM state
  should be scannable.
- **JTAG / boundary scan**: IEEE 1149.1 TAP for board-level test and for
  loading golden vectors into the core without a host CPU.
- **MBIST** for the SV and exp-LUT memories if SRAM macros are used.
- **BIST-style self-check**: a small on-chip comparator against a stored
  subset of the 2,146 golden vectors would give a simple pass/fail pin after
  reset; optional, area cost must be measured.

DFT insertion changes the netlist after synthesis; the golden-vector
equivalence check must be repeated post-DFT.

### 4.7 IO and pad ring

- Streaming input bus (24-bit data + 3 control bits) and output bus
  (48-bit + 3 status bits) → roughly 80 signal pads plus power/ground pads.
- If the surrounding system is 3.3 V, insert level shifters
  (`sky130_fd_sc_hvl`) between the pads and the 1.8 V core.
- Add ESD protection pads, power pads (`VPWR`/`VGND`), and decoupling
  capacitance. Exact pad count and ring size come from the floorplan step.
- Keep debug ports off the pad ring; they are removed in the ASIC wrapper.

## 5. Physical design flow (OpenLane 2 / OpenROAD)

Run under WSL2 or Linux with the SKY130 PDK installed. See
`flow/OPENLANE_SETUP.md` for installation commands.

| Step | Tool / action | Output / gate |
|---|---|---|
| 1. Prepare Verilog | GHDL `--synth` of `rtl/adhd_svc_asic.vhd` → Verilog netlist | `asic/build/adhd_svc_asic_netlist.v` |
| 2. RTL synthesis | Yosys + ABC, map to `sky130_fd_sc_hd` Liberty | Gate-level netlist, pre-layout `stat` |
| 3. Equivalence | Yosys `equiv` or golden-vector gate-level sim | Functional equivalence PASS |
| 4. Floorplan | OpenROAD: die/core area, pad ring, macro placement | Floorplan DEF |
| 5. Placement | Standard-cell placement, congestion/optimisation | Placed DEF |
| 6. CTS | Clock-tree synthesis, skew checks | Clocked DEF |
| 7. Routing | Global + detailed routing | Routed DEF, no DRC violations |
| 8. Extraction & STA | Parasitic extraction + OpenSTA, 10 ns constraint | WNS/TNS report; must be ≥ 0 slack |
| 9. Power/IR/EM | Dynamic and static power, IR drop, EM checks | Power report; no violations |
| 10. Physical verification | DRC, LVS, antenna, density, metal spacing | Clean KLayout/Magic checks |
| 11. GDSII | Stream-out | `adhd_svc_asic.gds` |
| 12. Tape-out | Submit to MPW shuttle | Silicon |

No step after 3 has been run. All resulting numbers are TBD.

## 6. Verification strategy

1. **RTL** — already done: 2,146 vectors, 0 mismatches (`../HARDWARE_VERIFICATION.md`).
2. **Post-synthesis gate-level simulation** — run the same 2,146 vectors on the
   mapped netlist with SKY130 cell models; require 0 mismatches.
3. **Formal equivalence** — Yosys `equiv` between the GHDL netlist and the
   mapped netlist, or equivalent checks in OpenLane.
4. **Post-layout timing** — STA with real parasitics at 10 ns; no setup or
   hold violations.
5. **Post-layout simulation with SDF** — re-run golden vectors with real
   delays to catch races not visible at RTL.
6. **Silicon bring-up** — clock, reset, then a known golden vector; compare
   `out_decision_value` and `out_decision` against the expected Q values.

The acceptance criterion for correctness is unchanged: **bit-exact decision
value and decision bit over all 2,146 vectors**.

## 7. Timing constraints

`constraints/adhd_svc.sdc` is a template:

- `create_clock -period 10` on `clk` (100 MHz target);
- input delays on `in_data`, `in_valid`, `in_last`, `rst`;
- output delays on `out_valid`, `out_decision_value`, `out_decision`, `busy`,
  `error_partial`;
- false paths from non-functional/debug endpoints if any remain.

These are constraints, not results. They must be adjusted to the real IO
timing of the host system before sign-off.

## 8. Deliverables and acceptance criteria

| Deliverable | Acceptance |
|---|---|
| ASIC wrapper RTL | Compiles with GHDL; only functional ports; `DEBUG_TAPS => false` |
| Synthesised netlist | Yosys completes; netlist loads back without errors |
| Golden-vector equivalence | 0 mismatches after synthesis (and after DFT/P&R) |
| Timing | WNS ≥ 0 at 10 ns after placement/routing |
| Physical verification | Zero DRC/LVS/antenna violations |
| GDSII | Clean stream-out and shuttle DRC |
| Research honesty | No clinical claims; report only measured figures |

## 9. Risks and honest limits

- **No area/timing/power numbers exist yet.** Anything quoted before synthesis
  and P&R would be invented. The 2,090-cell figure is a generic estimate from
  open-source tools, includes debug logic, and has no timing or power data.
- The 100 MHz / 7.23 µs numbers are FSM cycle arithmetic, not measured silicon
  timing. Meeting 10 ns depends on synthesis, placement, and routing.
- Memory macros are a later optimisation; inferred ROMs may be large and
  power-hungry.
- Feature extraction remains in software; this ASIC is not a complete
  EEG-front-end SoC.
- The clinical metrics on 19 test subjects have wide confidence intervals
  (AUROC CI includes 0.5). This is a research accelerator, not a diagnostic
  device.
- DFT, pad ring, and power analysis are not implemented here; they are part of
  the tape-out plan, not completed work.

## 10. Next steps

1. Run `python asic\flow\run_yosys.py --mode generic` (no PDK needed) and keep
   the log as evidence of ASIC synthesis intent.
2. Generate the ASIC wrapper Verilog with GHDL `--synth`.
3. Install WSL2 + OpenLane 2 + SKY130 (`flow/OPENLANE_SETUP.md`).
4. Run synthesis → equivalence → floorplan → P&R → sign-off.
5. Only after step 4, publish real area/timing/power numbers.
