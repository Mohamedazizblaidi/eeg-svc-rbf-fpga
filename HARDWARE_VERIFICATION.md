# SVC-RBF FPGA Core — Verification Status

**Research flag, never a diagnosis, not a medical device.**
The deployed model is the original subject-level SVC-RBF from `ml_project/`. No model, weights,
or thresholds were changed for the hardware implementation. This document records only what has
actually been verified. It deliberately contains **no hardware resource, timing, or power figures**.

---

## 1. Status at a glance

| Item | Status | Evidence |
|---|---|---|
| Deployed model preserved (SVC-RBF, 60 features, 60 SVs) | ✅ | `software_outputs/`, `hw/rtl/weights_pkg.vhd` |
| Integer golden model preserved | ✅ | `software_outputs/golden_reference.py` |
| Synthesizable VHDL-2008 core written | ✅ | `hw/rtl/*.vhd` (8 files) |
| Static port-map audit | ✅ PASS | `python hw/verify/rtl_audit.py` — 7 entities, 6 instantiations, 0 errors |
| **Software RTL emulation, all 2,146 vectors** | ✅ **PASS** | `python hw/verify/rtl_emulator.py` — 2146 vectors, 0 mismatches |
| Real HDL simulation, vector 0 (Architecture B) | ✅ PASS | `got=16813527/'1'`, `coef_acc=47549148` — matched golden exactly |
| Real HDL simulation, full 2,146-vector suite, Architecture B | ✅ **PASS** | GHDL: `SIM STATUS: PASS 2146 0 0`, `MISMATCHES=0` |
| Real HDL simulation, full 2,146-vector suite, Architecture A | ✅ **PASS** | GHDL: `SIM STATUS: PASS 2146 0 0`, `MISMATCHES=0`, 3,901 cycles/vector (after disabling debug taps for speed) |
| Open-source synthesizability + rough estimates | ✅ PASS | GHDL `--synth` → YoWASP Yosys `synth -noabc` → `open_source_resource_estimates.csv` |
| Vivado synthesis / implementation figures | ❌ **none exist** | No valid vendor synthesis ever completed; see §8 |

---

## 2. Deployed model and arithmetic

The hardware implements the exact integer algorithm in `software_outputs/golden_reference.py`:

1. **Scale** each of 60 raw features: `scaled = sat_signed(((raw − mean) × inv) >> 15, 16)`
2. **Kernel** for each of 60 support vectors:
   - `s2 = Σ (scaled[j] − SV[i][j])²`, saturated to 40 bits
   - `t  = sat_signed((4546 × s2) >> 30, 17)`, then clamped to `[0, 65504]`
   - `k  = LUT[idx] + round_shift((LUT[idx+1] − LUT[idx]) × frac, 5)`, clamped to `[0, 65536]`
3. **Decision**: `acc += dual[i] × k` over all SVs (48-bit), then `value = sat_signed(acc + intercept, 48)`, `bit = 1` iff `value > threshold`.

Authoritative constants (`software_outputs/formats.json`, mirrored in `hw/vectors/formats.json`):

| Quantity | Bits | Fractional bits | Notes |
|---|---:|---:|---|
| Raw input | 24 | 14 | signed |
| Inverse scale | 24 | 12 | signed |
| Scaled feature | 16 | 11 | signed, saturating |
| Support vector | 16 | 11 | signed |
| Dual coefficient | 16 | 8 | signed |
| Squared distance | 40 | 22 | signed, saturating |
| `t` (exponent argument) | 17 | 12 | signed |
| Kernel | 17 | 16 | unsigned, `1.0 = 65536` |
| Decision accumulator | 48 | 24 | signed |
| LUT depth / shift | 2049 / 5 | — | interpolation with `+16` rounding |
| Intercept / threshold | `−30735621` / `−814237` | — | Q as above |

*(Informal "Q8.8 / Q5.12 / Q8.24" labels appear in some RTL comments; the `bits` and `frac`
columns above from `formats.json` are authoritative.)*

---

## 3. Hardware architecture

- **Interfaces**: streaming `in_valid/in_ready/in_data/in_last`; `out_valid`, 48-bit decision value,
  decision bit, `busy`, `error_partial`. `top_uart.vhd` wraps the core with a UART framing layer.
- **FSM** (`hw/rtl/controller.vhd`):
  `IDLE → LOAD(60) → SCALE(61) → [SV_LOOP(G) → EXP → ACC] × 60 → FINISH → IDLE`
- Two configurations, selected by `N_LANES`:

| Configuration | `N_LANES` | `G = ceil(60/N_LANES)` | Cycles/vector | Time @ 100 MHz |
|---|---:|---:|---:|---:|
| A — resource-minimal | 1 | 60 | 3843 | 38.43 µs |
| B — higher throughput | 8 | 8 | 723 | 7.23 µs |

Cycle budget from `hw/tb/tb_svc_rbf_infer.vhd`:
`1 + 60 + 61 + 60×(G+2) + 1`. These are **analytical FSM counts**, not measured timing.

- **Modules**: `scaler_stage`, `sq_dist_mac` (one per lane), `exp_lut` (interpolating ROM),
  `coef_mac`, `svc_controller`, `svc_rbf_infer`, `weights_pkg` (generated constants), `top_uart`.
- **No vendor IP** is used; ROMs are inferred from VHDL constant arrays with `rom_style`.

---

## 4. Verification performed without Vivado

Both checks run with plain Python 3 (standard library only):

```bat
cd "C:\Users\ACER\Downloads\EEG ADHD"
python hw\verify\rtl_audit.py
python hw\verify\rtl_emulator.py
```

### 4.1 Static RTL audit — PASS

`hw/verify/rtl_audit.py` parses all entity port declarations in `hw/rtl/` and every
`entity work.*` instantiation, then reports unknown ports, missing inputs, and duplicate
associations. Result:

```
RTL-AUDIT: entities=7 instantiations=6
RTL-AUDIT: PASS -- no port-map errors
```

The informational lines are debug outputs intentionally left open at the `top_uart` core
instance and at the `exp_lut` instance — legal VHDL, and optimized away in synthesis.

### 4.2 Software RTL emulation — PASS over all 2,146 vectors

`hw/verify/rtl_emulator.py` is **not** the golden model. It mirrors the RTL operation by
operation — every fixed-point width, arithmetic shift, saturation, and both bug fixes — then
compares its decision value and bit against the expectations in
`hw/vectors/test_vectors.txt` (which were generated by the golden model). Result:

```
RTL-EMULATOR: vectors=2146 mismatches=0
RTL-EMULATOR: PASS -- bit-exact over all vectors
```

This is strong evidence that the *algorithm and arithmetic* of the RTL, including both fixes,
are bit-exact across the full data set. It does **not** replace HDL elaboration or synthesis.

### 4.3 Earlier real HDL simulation — vector 0 proven

Before Vivado was removed, `tb_debug_datapath` ran vector 0 on Architecture B in XSim 2018.2:

```
K34=65536                       (was 0 before the fix)
FINISH coef_acc=47549148        (golden: 47549148)
PROBE RESULT got=16813527/'1'   (golden: 16813527/'1')
err_count=0
```

This confirms the fixed `exp_lut` propagates correctly through the actual synthesized-intent
datapath for a complete vector.

### 4.4 Full-suite HDL simulation with GHDL — PASS (Architecture B)

`hw/verify/open_source/ghdl_flow.py` ran `tb_svc_rbf_infer` over all 2,146 vectors in GHDL
(a real VHDL simulator, not a Python model):
```
VECTORS=2146 MISMATCHES=0 LATENCY_MIN=781 LATENCY_MEAN=781 LATENCY_MAX=781
PASS: bit-exact against golden vectors
SIM STATUS: PASS 2146 0 0
```
This closes the gap left by the cancelled Vivado run for Architecture B. Architecture A was
then run with the debug taps disabled (`DEBUG_TAPS => false`) for speed and also passed:
```
VECTORS=2146 MISMATCHES=0 LATENCY_MIN=3901 LATENCY_MEAN=3901 LATENCY_MAX=3901
PASS: bit-exact against golden vectors
SIM STATUS: PASS 2146 0 0
```
Both architectures are therefore bit-exact against golden in a real VHDL simulator over the
full 2,146-vector set.

### 4.5 Predictions from the hardware model

To obtain predictions rather than just verification results:

```bat
python hw\verify\predict.py
```

`hw/verify/predict.py` drives the same bit-exact RTL emulator and writes
`hw/reports/hardware_predictions.csv` with columns `index, id, hardware_decision_q,
hardware_bit, expected_q, expected_bit, agrees_with_golden`. Running it on all 2,146 vectors
produced `agreements = 2146/2146`.

**Important:** that number is *hardware-model vs. golden equivalence*, **not** classification
accuracy. The vector file mixes original subjects with perturbed, edge, boundary, and error
cases, so no performance metric may be inferred from it. Any accuracy/AUC claim must come from
the held-out test and cross-validation reports in `ml_project/reports/`, with confidence
intervals. The tool also accepts an unlabeled file containing only 60 raw inputs per line, for
generating predictions on new data in the same fixed-point format.

---

## 5. Bugs found and fixed

### 5.1 `exp_lut` returned 0 at `t = 0`

The self-match support vector has distance ≈ 0, so `t = 0` and golden kernel = `LUT[0] = 65536`.
XSim 2018.2 resolved `resize(signed(65536), 17)` to zero, so the kernel became `0` and the
decision accumulator was short by `dual[33] × 65536 = 123,994,112`.

Isolated unit test before the fix:

```
T0   t=0    k=0        ← wrong
T1   t=1    k=65520    ← correct
T1770 t=1770 k=42541   ← correct
TMAX t=65535 k=0       ← correct
T0B  t=0    k=0        ← wrong
```

Fixed in `hw/rtl/exp_lut.vhd` by (a) bypassing the interpolation path when `frac = 0`, and
(b) routing `rv = 65536` into the explicit `to_unsigned` branch using `>=` rather than `>`.
After the fix all five checkpoints matched golden (`T0 → 65536`, `T0B → 65536`).

### 5.2 Decision accumulator not cleared between vectors

`coef_mac` reset only on the global `rst`, so `coef_acc` carried over from vector to vector.
The full-suite HDL run exposed this at vector 704:

```
MISMATCH vec 704 got 545200186/1 expected 9758984/1
```

The `+535,441,202` error equals the sum of the previous 703 vectors' kernel sums (~760k each).
Fixed by adding a `clr` input to `coef_mac`, driven as
`coef_clr = scale_en and f_cnt = 0` in `svc_rbf_infer.vhd`, clearing once per vector before any
accumulation.

---

## 6. Evidence trail

| Artifact | Meaning |
|---|---|
| `software_outputs/golden_reference.py` | authoritative integer golden model |
| `hw/vectors/test_vectors.txt` | 2,146 vectors with golden decision value and bit |
| `hw/vectors/*.mem`, `formats.json` | exported constants (also embedded in `weights_pkg.vhd`) |
| `hw/vectors/tb_input.txt` | numeric-only form of `test_vectors.txt`, rebuilt by `hw/tcl/rebuild_vectors.tcl` |
| `hw/verify/rtl_emulator.py` | full-set software equivalence check |
| `hw/verify/rtl_audit.py` | structural port-map check |
| `hw/tcl/run_debug.tcl`, `hw/tb/tb_debug_datapath.vhd` | staged per-SV probe used to find both bugs |
| `hw/tcl/run_exp_test.tcl`, `hw/tb/tb_exp_lut_unit.vhd` | isolated `exp_lut` unit test |
| `hw/build/sim_status.txt` | **empty** — no valid full-suite HDL status was ever written |
| `hw/reports/hardware_summary.csv` | **does not exist** — no synthesis has completed |

---

## 7. What is not verified

1. ~~Full-suite HDL simulation after the final fix.~~ **Resolved for both architectures** by GHDL
   (§4.4): the full 2,146-vector test passed with zero mismatches for A and B.
2. **VHDL compilation of the final edits by a synthesizer.** The static audit (§4.1) checks
   structure only. Tool-specific elaboration errors cannot be ruled out without a VHDL compiler.
3. **Any hardware figure.** No valid synthesis/implementation completed. An earlier
   `synth_1` experiment ran on a core that still contained bug 5.1 and is invalid — it must not
   be cited.

---

## 8. No hardware numbers — and how to get them later

There are **no** verified LUT, flip-flop, DSP48, BRAM, Fmax, WNS/TNS, or power values for this
core. Do not estimate or copy them from another design.

If a VHDL tool becomes available again:

0. **A small free alternative already exists.** `hw/verify/open_source/ghdl_flow.py` runs the full
   2,146-vector testbench in **GHDL** (portable ZIP, ~100 MB) and feeds GHDL's `--synth` netlist
   into **YoWASP Yosys** (`pip install yowasp-yosys`, ~7 MB) for synthesizability and rough cell
   estimates. See `hw/verify/open_source/README.md`. This closes the full-suite HDL simulation gap
   without reinstalling Vivado. Any resource numbers it produces are **open-source estimates**, not
   vendor implementation results, and must be labeled as such.

   GHDL is stricter than Vivado about some legal-but-unusual VHDL. Three **semantically equivalent**
   edits were made so the same RTL compiles in both tools:
   - generic-indexed saturation constants replaced with `to_signed(...)` literals;
   - the 48-bit FINISH saturation removed (a 48-bit value is already inside its own range, so the
     clamp was a no-op);
   - signals explicitly initialized to zero to avoid metavalue comparisons at time 0.
   
   None of these change the computed results; they only remove tool-specific elaboration issues.

1. **Strip the debug taps first.** `svc_rbf_infer.vhd` exposes ~18 `dbg_*` outputs and `exp_lut`
   exposes 7; they are instrumentation only. Leaving them attached to a top-level port will
   pull their support logic into synthesis and inflate utilization.
2. **Re-run full bit-exactness** (`source hw/tcl/run_archB.tcl`, then `run_archA.tcl`). The flow
   gates synthesis on `PASS`, so a failing simulation cannot produce numbers.
3. **Use only core-only constraints** (`hw/tcl/core_ooc.xdc`). Do not use a board XDC until its
   pin numbers have been verified against the official board master file.
4. **Parse real reports** into `hw/reports/hardware_summary.csv` and generate figures from that
   CSV only. `VIVADO_WORKFLOW.md` §§5–6 describes the exact procedure.
5. Record both architectures separately; the CSV must have one row per `RUN`.

---

## 9. Scope and research limitations

- The core accepts a **subject-level 60-feature vector**. Extraction of the original 380 features
  remains on the host; raw-EEG inference on the board is not implemented.
- Decision-bit equivalence with the deployed software SVC is recorded in
  `software_outputs/decision_rule.json` (`svc_predict_agreement = 1.0`). Any clinical
  performance statement (accuracy, AUC, confidence intervals) must come from the held-out test
  set / cross-validation reports in `ml_project/reports/`, never from this hardware document.
- No external validation cohort was used; the test partition is small and confidence intervals
  are correspondingly wide.
- **All outputs are research flags — never a diagnosis, and not a medical device.**
