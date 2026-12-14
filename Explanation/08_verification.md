# 8. What We Verified (and What We Did Not)

## The rule we followed

Never claim the hardware works unless its numbers match the trusted Python model exactly.
We call that Python model the **golden model** (`software_outputs/golden_reference.py`).

## What passed

### 1. Bundled synthetic edge cases — PASS

`hw/verify/rtl_emulator.py` is a Python program that copies the VHDL datapath operation by
operation: same bit widths, same shifts, same clamps, and both bug fixes. It is **not** the golden
model — it is a stand-in for the hardware. The public release includes synthetic edge cases only;
participant-level vectors have been removed.

Run:
```bat
python hw\verify\rtl_emulator.py
```

Result:
```
RTL-EMULATOR: vectors=8 mismatches=0
RTL-EMULATOR: PASS -- bit-exact over synthetic edge cases
```

Meaning: for all 8 bundled synthetic cases, the hardware model's decision value and bit match
golden exactly.

### 2. Historical HDL simulation of a participant-derived vector

An earlier real-simulator run passed on an individual participant-derived vector. The input and
prediction are intentionally omitted from this public release.

### 3. Static structure audit — PASS

`hw/verify/rtl_audit.py` checks that every port declared in VHDL is connected correctly wherever
the modules are used.
```
RTL-AUDIT: PASS -- no port-map errors
```

Meaning: no wiring mistakes were introduced by the bug fixes.

## What did NOT pass / was not completed

- Historical GHDL runs passed both architectures over the pre-cleanup participant-derived vector
  set. Those vectors are not included in this release.
- **No Vivado synthesis was ever completed.** The earlier `synth_1` attempt ran on a core that still
  had bug 1, so it is invalid and must not be cited. Open-source GHDL+Yosys synthesis did complete,
  but its numbers are estimates, not vendor figures.
- No board bitstream and no timing/power measurements exist.

## What this does and does not prove

| Statement | True? |
|---|---|
| The public emulator matches golden on all 8 bundled synthetic cases | Yes |
| Historical participant-derived vector set passed in GHDL for both architectures | Yes; inputs and per-vector results are not distributed |
| The VHDL files have correct port connections | Yes |
| We have measured Vivado LUT / DSP / MHz / power numbers | **No** — only rough open-source estimates |
| We have a board bitstream | **No** |
| This is a clinically validated device | **No** |

Research flag only — never a diagnosis, not a medical device.
