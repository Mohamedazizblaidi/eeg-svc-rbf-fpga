# STAGE 2 — RTL design (no simulation, no Vivado run)

**Research flag, never a diagnosis, not a medical device.**

Historical design record. Participant-derived vectors referenced in this report are not included
in the current public tree; the current verification flow uses synthetic edge cases.

## What was done

Synthesizable VHDL-2008 for the streaming SVC-RBF inference core, with a separate optional UART
board wrapper. No simulation, no synthesis, no Vivado invocation (no usable Vivado path was
provided). All resource/timing numbers below are **estimates for design choice only** — no
LUT/FF/BRAM/DSP/timing/power number is claimed as measured.

A Stage 1 export defect was found and fixed before RTL design: the exp LUT stores Q0.16 value
65536 (1.0), which does not fit in `unsigned(15 downto 0)` and would wrap to 0 in RTL. Stage 1
was re-run with `lut_bits = 17` (Q0.16 unchanged numerically). Golden outputs are unchanged
(reload verification: 0 mismatches / 2146 vectors). Storage reduction is still 74.7%.

## Architecture choice (before coding)

| Option | G = ceil(60/N_LANES) | Cycles/vector | Latency @100 MHz | Estimated DSP | Estimated BRAM | Comment |
|---|---:|---:|---:|---:|---:|---|
| A: N_LANES=1 | 60 | 1+60+61+60·(60+2)+1 = **3843** | 38.43 µs | ~4 | ~3 (SV 2 + LUT 1) | minimal area, slow |
| B: N_LANES=8 (chosen) | 8 | 1+60+61+60·(8+2)+1 = **723** | 7.23 µs | ~11 | ~17 if SV ROM replicated 8×, or distributed | good speed/area trade-off |

Processing several **support vectors** in parallel was also considered: it would require
duplicating the whole 60-feature distance datapath and a multi-port SV ROM, doubling/quadrupling
DSP and BRAM for a further ~2–4× latency reduction. For a single-subject research prototype at
7.23 µs/inference this is not justified. The design keeps one SV at a time and exposes
`N_LANES` so Architecture A is available by setting `N_LANES=1`, and faster variants by raising
it. `ROM_STYLE` selects block vs distributed ROM (distributed avoids BRAM replication when
many lanes read the SV table concurrently).

## Block diagram

```
                      +-------------------+
  in_data(24) ------->| raw buffer 60x24  |
  in_valid/in_ready   |  (LOAD, 60 cyc)   |
  in_last ----------->|                   |
                      +---------+---------+
                                | f_cnt
                                v
                      +-------------------+     MEAN_Q / INV_SCALE_Q ROM
                      | scaler_stage      |<---- (24b each, 60 entries)
                      | (raw-mean)*inv>>15|     sat -> Q4.11
                      +---------+---------+
                                | (registered, 1 cyc)
                                v
                      +-------------------+
                      | scaled buffer    |
                      | 60 x 16 (Q4.11)  |
                      +---------+---------+
                                |
              +-----------------+-----------------+   N_LANES parallel
              v                 v                 v
        +-----------+     +-----------+     +-----------+
        | sq_dist   |     | sq_dist   | ... | sq_dist   |  x = scaled_buf(g*L+k)
        | MAC 40b   |     | MAC 40b   |     | MAC 40b   |  sv = SV_Q(sv_cnt, g*L+k)
        +-----+-----+     +-----+-----+     +-----+-----+
              +---------------+---------------+
                              v  sum of lane accumulators = d2 (40b)
                    +-----------------------+
                    | t = (4546*d2)>>30     |  -> 17b Q5.12, clamp [0,65504]
                    +-----------+-----------+
                                v
                    +-----------------------+
                    | exp_lut (2049x17 ROM,|  idx=t>>5, frac=t&31,
                    | optional interp)      |  k = L0 + rshift((L1-L0)*frac+16,5)
                    +-----------+-----------+
                                v kq (17b Q0.16)
                    +-----------------------+
                    | coef_mac: acc +=      |  DUAL_Q(sv_cnt) Q8.8
                    | dual_i * kq (48b)     |  60 SVs loop
                    +-----------+-----------+
                                v
                    +-----------------------+
                    | FINISH: + INTERCEPT_Q,|  sat(48), compare > THRESHOLD_Q
                    | compare threshold     |
                    +-----------+-----------+
                                v
                 out_decision_value(48) / out_decision(1)

  controller (FSM): IDLE -> LOAD -> SCALE -> [SV_LOOP -> EXP -> ACC]x60 -> FINISH
```

## FSM state table

| State | Duration | Actions / enables | Next |
|---|---:|---|---|
| IDLE | 1 | `in_ready=1`; wait `in_valid`; reset counters, `out_valid=0` | LOAD |
| LOAD | 60 | capture `in_data` into `raw_buf(f_cnt)`; `in_last` with `f_cnt!=59` -> discard, `error_partial=1` | SCALE (or IDLE on error) |
| SCALE | 61 | 60 cycles drive scaler with `raw_buf(j)`; 1 extra cycle captures feature 59; write `scaled_buf`; `lanes_clr=1` on final cycle | SV_LOOP |
| SV_LOOP | G | `lanes_en=1`; lane k receives `scaled_buf(g·L+k)` and `SV_Q(sv_cnt, g·L+k)` (zero-padded past 59) | EXP |
| EXP | 1 | `exp_en=1`; combinational `t` from `d2`; LUT registered output | ACC |
| ACC | 1 | `coef_en=1`; `acc += dual(sv_cnt)·kq`; `lanes_clr=1`; increment `sv_cnt` or finish | SV_LOOP / FINISH |
| FINISH | 1 | `+INTERCEPT_Q`, saturate, `out_decision = (value > THRESHOLD_Q)`, `out_valid=1` | IDLE |

`rst` is synchronous and clears every register, buffer index, accumulator and `out_valid`:
a partially loaded vector is discarded with no output.

## Numeric format of every internal signal

| Signal | Width / type | Format | Meaning |
|---|---|---|---|
| `in_data`, `raw_buf` | 24 signed | Q10.14 | raw selected feature |
| `MEAN_Q`, `INV_SCALE_Q` | 24 signed | Q10.14 / Q12.12 | scaler constants |
| `scaler` product | 49 signed | Q10.26 | `(raw-mean)*inv`, shift 15 |
| `scaled_buf`, `SV_Q`, `lane_x`, `lane_sv` | 16 signed | Q4.11 | scaled feature / support vector |
| `d` | 17 signed | Q5.11 | `x - sv` |
| `d²` | 34 signed | Q10.22 | squared difference |
| `lane_acc`, `s2` | 40 signed | Q18.22 | squared-distance accumulator |
| `gamma_mult` | 32 integer | 4546 = round(γ·2²⁰) | integer γ multiplier |
| `γ·d²` product | 72 signed | integer | before `>>30` |
| `t_comb` | 17 signed | Q5.12 | exponent argument, clipped to [0,65504] |
| `idx`, `frac` | 11 / 5 unsigned | integer | `t>>5`, `t mod 32` |
| `EXP_LUT_Q`, `kq` | 17 unsigned | Q0.16 | exp(-t), 1.0 = 65536 |
| interp `diff`, `mul` | 18 / 23 signed | integer | LUT interpolation |
| `DUAL_Q` | 16 signed | Q8.8 | `alpha_i·y_i` (±31.43 -> ±8046) |
| coef product | 33 signed | Q8.24 | `dual·k` |
| `coef_acc`, `out_decision_value` | 48 signed | Q23.24 | decision sum / final decision value |
| `INTERCEPT_Q`, `THRESHOLD_Q` | 48 signed | Q23.24 | −30735621, −814237 |

Rounding and saturation are exactly those of `hw/python/golden.py`: arithmetic floor right
shifts, explicit `+16` before `>>5` in interpolation, two-sided clamp to the declared signed
width, and decision bit `value > THRESHOLD_Q`.

## ROM sizes and initialization

| ROM | Entries × width | Bits | Bytes | Source |
|---|---:|---:|---:|---|
| SV_Q | 3600 × 16 | 57,600 | 7,200 | `sv.mem` / `weights_pkg.vhd` |
| DUAL_Q | 60 × 16 | 960 | 120 | `dual.mem` |
| MEAN_Q | 60 × 24 | 1,440 | 180 | `mean.mem` |
| INV_SCALE_Q | 60 × 24 | 1,440 | 180 | `inv_scale.mem` |
| EXP_LUT_Q | 2049 × 17 | 34,833 | 4,355 | `exp_lut.mem` |
| **Total** | | **96,273** | **12,035** | (vs 47,581 B float64 joblib) |

All ROMs are initialised from the generated `weights_pkg.vhd` constants copied from Stage 1.
No vendor IP is used.

## Files

`hw/rtl/{scaler_stage,sq_dist_mac,exp_lut,coef_mac,controller,svc_rbf_infer,top_uart}.vhd`
and the generated `weights_pkg.vhd` (copy from `software_outputs/weights_pkg.vhd`; a transient
shell failure prevented the copy during this stage — `run_all.py` will perform it before any
analysis/elaboration in Stage 3).

## How to run (later stages)

`python run_all.py` will: regenerate Stage 1 artifacts, copy `weights_pkg.vhd` into `hw/rtl/`,
run `xvhdl`/`xelab` on the core and testbench, then `xsim`, all in batch mode with logs.

## Results

Design complete; bit-exactness is a design constraint inherited from the verified Stage 1 golden
model. No simulation or synthesis results exist yet, and none are claimed.

## Open issues

- Copy `weights_pkg.vhd` into `hw/rtl/` (shell was unavailable at the end of this stage).
- Stage 3 must prove bit-exactness with `xsim` against all 2,146 Stage 1 vectors; any mismatch is a
  bug to fix, never to tolerate.
- `top_uart.vhd` is optional and has not been simulated; its response scheduler must be verified.
- No Vivado path/tool was run; all DSP/BRAM numbers are estimates, not measurements.
