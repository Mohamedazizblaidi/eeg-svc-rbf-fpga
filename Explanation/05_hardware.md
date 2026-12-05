# 5. How the Hardware Works

## The whole design in one picture (words version)

```
60 raw numbers  ->  SCALER  ->  60 cleaned numbers
                                      |
                                      v
                    +---------------------------------+
                    |  For each of 60 support vectors: |
                    |  1. compare with the input       |
                    |  2. square and add differences   |
                    |  3. turn distance into similarity|
                    |  4. multiply by that SV's weight |
                    |  5. add to running total         |
                    +---------------------------------+
                                      |
                                      v
                          add intercept, compare threshold
                                      |
                                      v
                              decision value + bit
```

## The pieces

| VHDL file | Job in plain language |
|---|---|
| `controller.vhd` | The boss. It decides what happens each clock tick. |
| `scaler_stage.vhd` | Cleans one raw number into the format the model expects. |
| `sq_dist_mac.vhd` | Measures how different one feature is; does one slice of the distance sum. |
| `exp_lut.vhd` | Converts distance into similarity using a precomputed table. |
| `coef_mac.vhd` | Multiplies similarity by the support vector's weight and adds to the total. |
| `svc_rbf_infer.vhd` | Connects everything together. |
| `weights_pkg.vhd` | Holds all the trained numbers (means, scales, support vectors, weights, table). |
| `top_uart.vhd` | Optional wrapper that lets you talk to the core over a serial port. |

## The step-by-step order (state machine)

The controller walks through these states:

1. **IDLE** — waiting for a new subject.
2. **LOAD** — receive the 60 numbers, one per clock tick.
3. **SCALE** — clean all 60 numbers.
4. **SV_LOOP** — compare the subject with one support vector (repeated 60 times).
5. **EXP** — convert the distance into similarity.
6. **ACC** — add the weighted similarity to the running total.
7. **FINISH** — add the intercept, clamp, produce the value and bit, then go back to IDLE.

You can remember it as: **load → clean → compare 60 times → add → decide**.

## What happens if the input is incomplete?

The controller raises an `error_partial` signal and throws the vector away. It does not produce a
decision from partial data. The testbench checks that this never happens for correctly framed
vectors.

## How long does one subject take?

From the state machine counts:

| Version | Cycles per subject | Time at 100 MHz |
|---|---:|---:|
| Architecture A | 3843 | 38.43 µs |
| Architecture B | 723 | 7.23 µs |

These are **calculated from the design**, not measured on a chip. Say that explicitly.

## Why the clock speed is only a target

We used a 10 ns clock in the design (100 MHz). Without synthesis we cannot prove the circuit
actually closes timing at that speed. So the times above are "if it runs at 100 MHz", not proven
hardware timing.

Research flag only — never a diagnosis, not a medical device.
