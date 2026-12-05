# 4. Why Integers Instead of Decimals

## The problem

The Python model uses floating-point numbers. FPGAs can do floating point, but it costs a lot of
chips and power. For a small research flag, we want the cheapest possible design.

## The solution: fixed point

A fixed-point number is just an integer with an agreed imaginary decimal point. We store an
integer, but we agree that its last N bits mean "after the decimal point".

Example: if we agree on 2 fractional bits, the stored integer `1011` means `10.11` in binary,
which is 2.75 in decimal. The decimal point never moves — hence "fixed point".

## The formats we use

| Thing | Stored as | Meaning |
|---|---|---|
| Raw EEG feature | signed 24-bit | 14 bits after the point |
| Mean / inverse scale | signed 24-bit | inv has 12 bits after the point |
| Scaled feature | signed 16-bit | 11 bits after the point |
| Support vector | signed 16-bit | 11 bits after the point |
| Weight (dual) | signed 16-bit | 8 bits after the point |
| Squared distance | signed 40-bit | 22 bits after the point |
| `t` (exponent input) | signed 17-bit | 12 bits after the point |
| Kernel similarity | unsigned 17-bit | 16 bits after the point; `1.0 = 65536` |
| Decision accumulator | signed 48-bit | 24 bits after the point |

All of these are written down authoritatively in `software_outputs/formats.json`.

## What is saturation?

A 16-bit signed number can only hold values from −32768 to +32767. If the math produces a bigger
number, we clamp it to the nearest limit. That is called **saturation**. The golden Python model
does the same thing, using a `sat()` function. We must clamp in exactly the same places or the
hardware will disagree with Python.

## What is the look-up table?

Computing `exp()` directly in hardware is expensive. Instead we precompute the answer for many
values of `t` and store them in a table (a ROM). There are 2049 entries. Between entries we do a
simple straight-line interpolation (linear interpolation). The table values come straight from
the exported golden constants — we did not invent them.

## Why "bit-exact" matters

"Bit-exact" means: given the same input integers, the hardware produces exactly the same output
integers as the golden model. Not "close", not "approximately" — identical. For a research flag
that is the right standard, because any difference means we do not actually know what the chip
computes.

Research flag only — never a diagnosis, not a medical device.
