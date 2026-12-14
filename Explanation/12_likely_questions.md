# 12. Likely Questions and Simple Answers

## About the science

**Q: Why not classify each EEG row?**
A: The label belongs to the person, not to each time point. Rows from one person are nearly
identical statistically. Random row splitting would put the same person in training and testing,
which gives fake results. We aggregate to one row per subject and use grouped cross-validation.

**Q: How many subjects were there?**
A: 121 — 61 ADHD and 60 Control, aged 7 to 12.

**Q: How well does it work?**
A: On the untouched 19-subject test set, balanced accuracy was 0.739 and ROC-AUC was 0.733.
The 95% confidence intervals are [0.518, 0.917] and [0.478, 0.936]. Because the ROC-AUC interval
crosses 0.5 and there are only 19 subjects, this is not statistically conclusive.

**Q: Is this validated for clinical use?**
A: No. No external cohort, no clinical metadata, wide intervals. It is explicitly research-only.

**Q: Why SVC and not a neural network?**
A: The deployed model was already chosen and validated in the ML work; the hardware task was to
copy it exactly, not to pick a new model. It is also a good hardware fit: fixed operation count,
simple arithmetic.

**Q: What are C and gamma?**
A: Settings that control how the SVC fits and how quickly similarity falls with distance. They
were chosen by a search inside cross-validation. Values: C = 31.43, gamma = 0.004335.

## About the hardware

**Q: What is an FPGA?**
A: A chip whose digital circuits you can define after it is manufactured. You describe the circuit
in a language like VHDL, and tools turn that description into actual wiring on the chip.

**Q: What does "bit-exact" mean?**
A: Given the same input integers, the hardware produces exactly the same output integers as the
golden Python model. Not approximately — identical.

**Q: Why not use floating point?**
A: It uses far more chip area and power. Fixed-point integers are enough here and are cheaper.

**Q: What is the look-up table for?**
A: It stores precomputed exponential values, so the chip does not have to calculate `exp()` itself.
There are 2049 entries with linear interpolation between them.

**Q: What are the two architectures?**
A: The same classifier with different parallelism. A uses one distance unit (small, ~38 µs per
subject at target clock); B uses eight (faster, ~7 µs). Both give identical answers.

**Q: Which one is better?**
A: Depends on the goal — A is smaller, B is about five times faster. I can only give rough
open-source estimates; real area and power were never measured with Vivado.

**Q: What does the core actually receive?**
A: One subject's 60 already-selected features as signed 24-bit integers. Raw EEG feature extraction
stays on the host computer.

**Q: What happens with a broken or incomplete input?**
A: The controller signals `error_partial` and discards the vector instead of making a decision.

## About the verification

**Q: How do you know the hardware is correct?**
A: The bundled synthetic edge cases match the golden model in the software mirror, and a
structural audit found no port wiring errors. Historical full participant-derived simulations
are recorded, but those inputs and per-vector results are not included.

**Q: Did you test all vectors in the real simulator?**
A: Historical GHDL runs covered the former full vector set for both architectures. The current
public repository includes only synthetic vectors, so those historical runs cannot be reproduced
from the bundled inputs.

**Q: What were the bugs?**
A: (1) An exact self-match produced similarity 0 instead of 65536. (2) The decision accumulator
was not cleared between subjects, so later answers included earlier ones.

**Q: Do you have LUT / DSP / power numbers?**
A: No. No valid Vivado synthesis completed. Open-source GHDL/Yosys produced rough estimates, but
they are not vendor figures and include debug logic.

**Q: What is `hardware_predictions.csv`?**
A: A local output from the bit-exact hardware model. By default it contains results for synthetic
edge cases; it is ignored by Git. Agreement means equivalence, **not** classification accuracy.

**Q: Can you produce predictions on new data?**
A: Yes, with `python hw\verify\predict.py --input <file>`. The file needs 60 raw fixed-point
features per line.

## About the limits

**Q: Is it a medical device?**
A: No. Research flag only. Never a diagnosis.

**Q: Why did you stop using Vivado?**
A: It degraded the SSD after installation and use, so it had to be removed. The work explains what
was verified before that and what remains.

**Q: What would you do next if tools were available?**
A: Strip the debug ports, run the full simulation gate again for both architectures, run synthesis
and implementation with core-only constraints, then parse real reports into the hardware summary.
