# 16. What We Do NOT Have — Say This Clearly

This page is short on purpose. If someone asks for a number we do not have, read from here.

## The three sentences to say

1. **We do not have Vivado hardware numbers.**
2. **We do not have a bitstream.**
3. **This is a research flag, not a diagnosis and not a medical device.**

---

## 1. No Vivado hardware numbers

We cannot say:

| We cannot say | Why not |
|---|---|
| "It uses X LUTs" | Vivado never finished a valid synthesis |
| "It uses X DSP blocks" | Same reason |
| "It uses X BRAMs" | Same reason |
| "It runs at X MHz" | No timing report exists; 100 MHz is only a design target |
| "It uses X watts" | No power report exists |

**What we do have instead:** rough estimates from free open-source tools (GHDL + Yosys). They are
labelled as estimates. They are not vendor numbers, and they include the debug logic.

**Say it like this:**
> "I have open-source estimates, not Vivado results. I will not quote chip numbers I did not
> measure."

**Important:** an old `synth_1` run exists, but it was done on a core that still had a bug. It is
invalid. Do not mention it as evidence.

---

## 2. No bitstream

A bitstream is the file that actually configures an FPGA chip. We do not have one.

Why:
- It needs place-and-route (turning the netlist into real chip locations and wires).
- The free tools for this Xilinx chip are still experimental and were not used.
- So there is no `.bit` file, and nothing was run on a real board.

**Say it like this:**
> "The design was simulated and synthesized, but never placed on a real chip, so there is no
> bitstream and no measured board result."

---

## 3. Research flag only

Every output is a **research flag**.

It is:
- not a diagnosis,
- not a medical device,
- not validated for clinical use.

The ML test set has only 19 subjects and wide confidence intervals. The hardware matches the
research model exactly, but that does not make it a clinical tool.

**Say it like this:**
> "This reproduces a research classifier as a hardware flag. It is not a diagnosis and not a
> medical device."

---

## Quick table for a slide

| Thing | Do we have it? |
|---|---|
| Bundled synthetic emulator checks, 8 cases | ✅ Yes |
| Historical GHDL run, 2,146 participant-derived vectors, both architectures | ✅ Passed; inputs are not included |
| Rough open-source resource estimates | ✅ Yes |
| Vivado LUT / DSP / BRAM / Fmax / power numbers | ❌ No |
| Current public GHDL rerun in this cleanup | ❌ No — GHDL was unavailable |
| Bitstream / real-board test | ❌ No |
| Clinical validation | ❌ No |
| Research flag | ✅ Yes — and only that |

---

## If you are asked for something you do not have

> "I don't have a measured value for that, so I won't guess. What I can show is the exact
> bit-exact comparison against the Python golden model."

That answer is honest and holds up under questions.

Research flag only — never a diagnosis, not a medical device.
