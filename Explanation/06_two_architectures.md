# 6. The Two Versions — Small vs Fast

We built the same classifier twice. The only difference is how many distance units work in
parallel. We call that number `N_LANES`.

## The idea

Each subject has 60 features. The hardware compares all 60 features with each support vector.
You can do those 60 comparisons:
- one at a time (1 lane), or
- eight at a time (8 lanes).

More lanes = more hardware but fewer clock ticks.

## Side by side

| | Architecture A | Architecture B |
|---|---|---|
| `N_LANES` | 1 | 8 |
| Feature groups per support vector | 60 | 8 |
| Cycles per subject | 3843 | 723 |
| Time at 100 MHz (target) | 38.43 µs | 7.23 µs |
| Hardware cost | smallest | larger |
| When to choose | tightest chip / lowest power | fastest answer |

The cycle formula is in `hw/tb/tb_svc_rbf_infer.vhd`:
`1 + 60 + 61 + 60 × (G + 2) + 1`, where `G = ceil(60 / N_LANES)`.

## Does changing lanes change the answer?

No. Integer addition gives the same result regardless of grouping order, so both versions are
bit-exact with the same golden model. Architecture B was the one used for the detailed single-
subject simulation; the full software emulation checks the arithmetic that both use.

## What we cannot say

We cannot say "B uses X LUTs and A uses Y LUTs", because synthesis never completed. We also cannot
say which one actually meets 100 MHz on the target chip. We can only say which one is expected to
be smaller and which is expected to be faster, based on the design.

If someone asks "which is better?":
> "It depends on the goal. A is the minimal version; B is about five times faster. I would need
> synthesis results to compare their real area and power, and I do not have those."

Research flag only — never a diagnosis, not a medical device.
