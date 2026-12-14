# 1. The Whole Story on One Page

## What was the goal?

Take an already-trained research classifier (ADHD vs Control from EEG) and rebuild it in
digital hardware (an FPGA) so it could run as a small, low-power classification flag.

We did **not** train a new model. We did **not** change the model. We copied it exactly.

## What is the input and output?

- **Input:** one subject's summary — 60 numbers (features) extracted from their EEG.
- **Output:** one decision value and one bit (0 = Control, 1 = ADHD), used only as a research flag.

We work at the **subject level**, not at the level of individual EEG rows. That matters because
all rows from one person share the same label; treating them as separate examples would be a
methodological mistake.

## What model did we copy?

An **SVC-RBF** (Support Vector Classifier with a radial-basis / Gaussian kernel). Think of it as:
- it remembers 60 "example subjects" (support vectors),
- for a new subject it measures how similar the new subject is to each example,
- it adds up the examples' votes, weighted by how important each example is,
- the sign of the total gives the class.

## Why hardware at all?

The deployed model is small and uses only simple math. That makes it a good candidate for a
cheap FPGA. The hardware version processes one subject in tens of microseconds instead of
using a full computer.

## What did we actually build?

A set of VHDL files (a hardware description language) that describe:
1. a **scaler** that converts raw numbers into the fixed format the model expects,
2. a **distance unit** that compares the subject to each of the 60 examples,
3. an **exponential look-up table** that turns distance into similarity,
4. an **accumulator** that adds the weighted votes,
5. a small **state machine** that controls the order of operations.

There are two versions:
- **Architecture A:** one distance unit. Small, slow (~38 µs per subject).
- **Architecture B:** eight distance units in parallel. Bigger, fast (~7 µs per subject).
Those times are analytical estimates from the state machine, **not measured hardware timings**.

## How did we know the hardware was right?

We did not trust it by eye. We compared it, number by number, against the original Python model
which we call the **golden model**. We found and fixed two real bugs this way:
1. a self-match produced a kernel of 0 instead of 1 (the `t = 0` case);
2. the decision accumulator was not reset between subjects, so later answers carried earlier ones.

After the fixes, the current public software mirror matches the golden model on **eight bundled
synthetic edge cases**. Historical full participant-derived simulations passed before the
release cleanup, but their inputs and individual results are not included.

## What did we NOT finish?

We could not run synthesis (the step that turns VHDL into real chip numbers) because Vivado
had to be uninstalled after it damaged the SSD. So we have **no** LUT, DSP, MHz, or power figures.
We do not guess them.

## One-sentence ending

The research model was copied into an integer-only hardware design and checked against the
original on synthetic edge cases; historical aggregate results are documented, while hardware
resource numbers remain unmeasured.

Research flag only — never a diagnosis, not a medical device.
