# 7. The Two Bugs We Found (and How)

This is the best part of the story. We did not guess that the hardware worked — we checked it
number by number, and that found two genuine bugs.

## Bug 1: the self-match kernel became zero

### The symptom

For one support vector, the input subject is essentially identical to the stored example. The
distance should be 0, so the similarity should be `exp(0) = 1`, stored as `65536`. The hardware
gave `0`.

That one wrong number changed the decision by exactly `1892 × 65536 = 123,994,112` in the
accumulator. Everything else matched.

### How we found it

We built a tiny test that feeds the exponential look-up table five values:

| Input `t` | Expected | Got before fix |
|---:|---:|---:|
| 0 | 65536 | **0** ← wrong |
| 1 | 65520 | 65520 |
| 1770 | 42541 | 42541 |
| 65535 | 0 | 0 |
| 0 again | 65536 | **0** ← wrong |

Only `t = 0` failed. We then added internal debug outputs and saw that the table value was
correct (65536) but the final conversion to 17 bits turned it into 0. The simulator
(XSim 2018.2) mishandled `resize(signed(65536), 17)` at exactly the boundary.

### The fix

In `exp_lut.vhd`:
- when the interpolation fraction is 0, skip the interpolation math entirely and use the table
  value directly;
- use `>=` instead of `>` so the boundary value 65536 takes the explicit safe branch.

After the fix, all five checkpoints matched.

## Bug 2: the accumulator was never cleared

### The symptom

The first subject was correct. Later subjects were wrong. At subject 704 the hardware gave
`545,200,186` where golden expected `9,758,984` — a difference of `535,441,202`.

### How we understood it

The difference was far too large for one wrong multiplication. Dividing it by 704 subjects gives
about 760,000 per subject — a normal-sized contribution. So the hardware was **carrying the sum
of all previous subjects** into the current one.

Looking at the code confirmed it: the weighted-sum unit only reset on the global reset signal,
not at the start of each new subject.

### The fix

- Added a `clr` input to `coef_mac.vhd`.
- In `svc_rbf_infer.vhd`, drive `clr` once at the first scaling cycle of each subject.

Now every subject starts from zero, as the golden model does.

## The lesson

> Small fixed-point boundaries and missing resets are exactly the kind of bug that "looks fine"
> in a demo but silently corrupts results. Comparing every intermediate value against a trusted
> reference is what caught them.

Research flag only — never a diagnosis, not a medical device.
