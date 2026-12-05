# 8. What We Verified (and What We Did Not)

## The rule we followed

Never claim the hardware works unless its numbers match the trusted Python model exactly.
We call that Python model the **golden model** (`software_outputs/golden_reference.py`).

## What passed

### 1. Full-set software emulation — PASS

`hw/verify/rtl_emulator.py` is a Python program that copies the VHDL datapath operation by
operation: same bit widths, same shifts, same clamps, and both bug fixes. It is **not** the golden
model — it is a stand-in for the hardware.

Run:
```bat
python hw\verify\rtl_emulator.py
```

Result:
```
RTL-EMULATOR: vectors=2146 mismatches=0
RTL-EMULATOR: PASS -- bit-exact over all vectors
```

Meaning: for all 2,146 vectors, the hardware model's decision value and bit match golden exactly.

### 2. Real HDL simulation of one full subject — PASS

Before Vivado had to be removed, we ran one complete subject on Architecture B in the real
simulator:
```
K34=65536                       (the bug-1 fix, visible in the full datapath)
FINISH coef_acc=47549148        (golden: 47549148)
PROBE RESULT got=16813527/'1'   (golden: 16813527/'1')
```

Meaning: the VHDL itself, not just a Python copy, produced the right answer for a complete vector.

### 3. Static structure audit — PASS

`hw/verify/rtl_audit.py` checks that every port declared in VHDL is connected correctly wherever
the modules are used.
```
RTL-AUDIT: PASS -- no port-map errors
```

Meaning: no wiring mistakes were introduced by the bug fixes.

## What did NOT pass / was not completed

- The original Vivado/XSim 2,146-vector run was stopped when it exposed bug 2. That gap has since
  been closed with **GHDL**: both architectures passed all 2,146 vectors in a real VHDL simulator.
- **No Vivado synthesis was ever completed.** The earlier `synth_1` attempt ran on a core that still
  had bug 1, so it is invalid and must not be cited. Open-source GHDL+Yosys synthesis did complete,
  but its numbers are estimates, not vendor figures.
- No board bitstream and no timing/power measurements exist.

## What this does and does not prove

| Statement | True? |
|---|---|
| The hardware arithmetic matches golden on all 2,146 vectors (software model) | Yes |
| Every vector verified in a real VHDL simulator for both architectures (GHDL) | Yes — `PASS 2146 0 0` for A and B |
| The VHDL files have correct port connections | Yes |
| We have measured Vivado LUT / DSP / MHz / power numbers | **No** — only rough open-source estimates |
| We have a board bitstream | **No** |
| This is a clinically validated device | **No** |

Research flag only — never a diagnosis, not a medical device.
