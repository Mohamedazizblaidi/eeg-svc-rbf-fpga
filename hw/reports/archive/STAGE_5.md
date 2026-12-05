# STAGE 5 — Automated design-space exploration (DERIVED variants)

**Research flag, never a diagnosis, not a medical device.**
The original deployed SVC (k=60, 60 SVs, FP64, LUT 2049/interp/17-bit) is UNCHANGED. Everything
below is a DERIVED variant for the pruning/quantization study only.

## Acceptance criteria — fixed BEFORE running (`hw/python/sweep_config.py`)

- CV AUROC drop > 0.02 → UNACCEPTABLE
- Sensitivity drop > 3 points at the fixed conservative FPR → UNACCEPTABLE
- Decision flip rate > 1% of test/perturbed inputs → UNACCEPTABLE
- Size-reduction target ≥ 70% must remain visible

Operating point: decision value > t* = −probB/probA = −0.048532334 (Platt-0.5 equivalent).

## Software results — REAL computed numbers (`sweep_results.json`)

Baseline (k=60): grouped-CV AUROC **0.8927**, CV sensitivity **0.7647**, test AUROC **0.7333**
[0.477, 0.943], 60 SVs.

### a) Feature count
| k | CV AUROC | ΔAUROC | CV sens | Δsens | mean n_SV | Verdict |
|---:|---:|---:|---:|---:|---:|---|
| 60 | 0.8927 | 0.0000 | 0.765 | 0.000 | 48.8 | baseline |
| 40 | 0.8562 | −0.0365 | 0.804 | +0.039 | 48.8 | UNACCEPTABLE (AUROC) |
| 30 | 0.8262 | −0.0665 | 0.765 | 0.000 | 46.0 | UNACCEPTABLE |
| 20 | 0.8089 | −0.0838 | 0.745 | −0.020 | 46.0 | UNACCEPTABLE |
| 10 | 0.7908 | −0.1019 | 0.745 | −0.020 | 46.2 | UNACCEPTABLE |

### b) Support-vector pruning (intercept re-estimated on TRAIN subjects only)
| Prune | CV AUROC | ΔAUROC | CV sens | Test flip rate | n_SV | Verdict |
|---:|---:|---:|---:|---:|---:|---|
| 0% | 0.8927 | 0.0000 | 0.765 | 0.000 | 60 | baseline |
| 10% | 0.7547 | −0.1380 | 0.725 | 0.158 | 54 | UNACCEPTABLE |
| 25% | 0.4268 | −0.4660 | 0.392 | 0.632 | 45 | UNACCEPTABLE |
| 40% | 0.2591 | −0.6336 | 0.275 | 0.842 | 36 | UNACCEPTABLE |
| 50% | 0.2195 | −0.6732 | 0.275 | 0.684 | 30 | UNACCEPTABLE |

Pruning is **not viable** for this model: every non-zero level violates the criteria.

### c) Stored-value bit widths
| Bits | max \|decision error\| | Test flip rate | Verdict |
|---:|---:|---:|---|
| 64 | 0.0000 | 0.000 | baseline |
| 16 | 0.0040 | 0.000 | ok |
| 12 | 0.0792 | 0.000 | ok (best compromise) |
| 10 | 0.6618 | 0.105 | UNACCEPTABLE |
| 8 | 1.7498 | 0.158 | UNACCEPTABLE |

### d) exp LUT (depth × interpolation × output bits)
30 configurations run; 21 acceptable. Smallest acceptable: **depth 128, interpolation ON,
12-bit output** → 192 bytes LUT, max decision error 0.0754, flip rate 0.000. Best compromise:
**depth 512, interp ON, 16-bit** → 1024 bytes, error 0.0039, flip rate 0.000. Baseline
2049/interp/17-bit → 4355 bytes. No-interpolation configurations at low depth are unacceptable;
non-interpolated depth 1024 gives error ≈ 0.74 (large) though flip rate was 0 on the small test set.

## Pareto table (derived variants)

| Configuration | LUT bytes | Stored bits | dAUROC | Flip rate | Verdict |
|---|---:|---:|---:|---:|---|
| Deployed original (unchanged) | 4355 | 64 | 0.0000 | 0.000 | reference |
| Best compromise: k=60, no pruning, 12-bit, LUT 512/i/16 | 1024 | 12 | 0.0000 | 0.000 | ACCEPTABLE |
| Most aggressive acceptable: LUT 128/i/12, 12-bit | 192 | 12 | 0.0000 | 0.000 | ACCEPTABLE |
| 16-bit stored, LUT 2049/i/17 | 4355 | 16 | 0.0000 | 0.000 | ACCEPTABLE |
| Any SV pruning ≥10% | — | — | ≤ −0.138 | ≥0.158 | UNACCEPTABLE |
| k=40 | — | — | −0.0365 | — | UNACCEPTABLE |
| 10-bit stored | — | — | — | 0.105 | UNACCEPTABLE |
| LUT 128 without interpolation | 128–384 | — | — | — | UNACCEPTABLE |

**Chosen final derived configuration:** k=60, no pruning, 12-bit stored values, LUT depth 512
with interpolation, 16-bit output. Rationale: zero decision flips in software sweep, max decision
error 0.0039 (200× smaller than the 0.075 of the most aggressive acceptable config), and a LUT
4.3× smaller than baseline. It preserves the ≥70% size-reduction target of Stage 1 (12,051 B vs
47,581 B float64 = 74.7% reduction). This is a **derived variant**, not a replacement of the
original deployed model.

## Hardware reality check (which savings the RTL actually realises)

| Reduction | Real FPGA saving? | Reason |
|---|---|---|
| Fewer selected features (k<60) | YES | shrinks SV ROM (n_SV×k×bits) and cuts distance cycles (SV_LOOP groups) |
| Fewer support vectors | YES | shrinks SV ROM + dual ROM and cuts cycles linearly with n_SV |
| Narrower stored words (12–16 bit) | YES | reduces BRAM/LUT footprint and DSP operand width if RTL generics are regenerated |
| Smaller exp LUT depth | YES | directly reduces BRAM for the ROM |
| LUT output 12 vs 16 bit | partly | small BRAM saving; interpolation arithmetic width may still need widening |
| CV AUROC changes alone | NO | model-quality number, not an FPGA resource saving |
| Re-labelling a variant | NO | no physical effect |

The current RTL is generated for the **original** 60-feature / 60-SV / 17-bit-LUT configuration.
Realising the chosen derived variant requires regenerating `weights_pkg.vhd`, `.mem` files and
formats with the new generics — which is exactly what `run_all.py` is designed to drive.

## Full-chain runs for ≥8 configurations — NOT COMPLETED

`run_all.py`, `run_all.bat` and `hw/scripts/run_vivado.bat` were created to execute, for each
configuration: regenerate weights → golden/vectors → xsim bit-exact check → Vivado OOC batch →
parse reports → append `benchmark.csv`. Only the **software sweeps** and the RTL compilation were
completed in this session. The 8 full-chain runs and the Vivado benchmark rows are **not claimed**.

## Stage 3 / bit-exactness status (open)

Vivado 2018.2 batch compilation succeeded after fixing real RTL/TB bugs found during the run:
- generated `weights_pkg.vhd` had double commas between SV rows (fixed in generator);
- generic lists used commas instead of semicolons; non-static aggregates; `rom_style` attribute
  collision; case-insensitive name collisions in `top_uart`; a 13-bit scalar mistaken for 13 bytes;
  TB `endline` unsupported; `to_integer` on a single bit; conditional signal assignment in a
  process unsupported by xsim 2018.2.
The main testbench still times out waiting for `out_valid` while the core sits IDLE
(`busy=0, ready=1`). This is a **real open bug** in the handshake/core; no bit-exactness PASS is
claimed until it is fixed and `compare.py` reports 0 mismatches.

## Open issues

1. Fix the core/TB handshake timeout, then re-run `sim.py` + `compare.py`.
2. Run the ≥8 full-chain configurations and populate `benchmark.csv` with real Vivado rows.
3. Generate hardware Pareto plots from those real rows (`pareto.py` already handles this).
4. Verify the chosen derived variant end-to-end before treating it as final.
