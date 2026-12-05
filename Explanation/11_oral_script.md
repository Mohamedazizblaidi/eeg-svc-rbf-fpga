# 11. A Five-Minute Explanation You Can Read Aloud

The text below is written to be spoken. Square brackets are cues — do not read them.

---

## Opening (30 seconds)

"Good [morning/afternoon]. I'm going to explain a small hardware version of a research classifier
for ADHD versus Control using EEG data.

Before I start: this produces a **research flag only**. It is not a diagnosis and it is not a
medical device. I'll repeat that at the end."

## The problem (45 seconds)

"The data comes from 121 children, 61 with ADHD and 60 controls, aged seven to twelve. Each has
19 EEG channels recorded at 128 hertz. That gives over two million rows, but those rows are not
two million independent examples — they are thousands of time points from the same person, all
with the same label.

So we work at the subject level. We summarise each person into 380 features, then keep the best
60. The task is simply: ADHD or Control."

## The model (60 seconds)

"The model we deployed is a support vector classifier with an RBF kernel. In plain terms, it
remembers 60 example subjects. For a new subject it measures similarity to each example, weights
each similarity by how important that example is, adds them all up, and compares the total with a
threshold.

The similarity is a Gaussian: close subjects get a score near one, distant ones near zero. The
final settings — C equals 31.43 and gamma equals 0.004335 — came from a search with grouped
cross-validation, never from tuning on the test set.

On the untouched 19-subject test set, balanced accuracy was 0.739, with a 95 percent confidence
interval from 0.518 to 0.917. The ROC-AUC interval includes 0.5, so this is not statistically
conclusive. I want to be clear about that."

## Why hardware (30 seconds)

"We rebuilt this exact model in VHDL, a hardware description language, because the computation is
small and regular: 60 comparisons and 60 weighted additions, no training on the chip. That makes
it a good fit for a cheap FPGA."

## The design (60 seconds)

"The hardware has five main steps. First, a scaler cleans each of the 60 raw numbers. Second, a
distance unit compares the subject with one support vector. Third, a look-up table turns that
distance into similarity. Fourth, an accumulator adds the weighted similarity. Fifth, a state
machine repeats this 60 times and then produces the final decision.

We built two versions. Version A uses one distance unit — smallest, about 38 microseconds per
subject at the target clock. Version B uses eight in parallel — about 7 microseconds. Those are
design estimates, not measured chip timings."

## The verification story (60 seconds)

"Here's the part I'm most proud of. We did not just assume the hardware was right. We compared it,
number by number, against the original Python model, which we call the golden model.

That found two real bugs. First, when a subject matched a stored example exactly, the similarity
should be one, stored as 65536, but the hardware produced zero. We traced it to a boundary case in
the look-up table's output conversion and fixed it.

Second, the first subject was correct but later ones were wrong. At subject 704 the answer was too
large by 535 million. That turned out to be the sum of all previous subjects — the accumulator was
never cleared between subjects. We added a per-subject clear.

After both fixes, a software model that mirrors the VHDL exactly matches the golden model on all
2,146 vectors, and one complete subject was verified in a real VHDL simulator."

## The honest limit (30 seconds)

"What I could not finish is synthesis — the step that produces real chip area, speed, and power
numbers. Vivado had to be removed after it damaged the SSD, so I have no measured hardware figures.
I will not estimate them. The documentation says this clearly."

## Closing (15 seconds)

"So: the research model was copied bit-for-bit into an integer-only hardware design and checked
against the original across the full vector set. It remains a research flag, never a diagnosis,
and not a medical device. Thank you — what would you like to ask?"

---

## If you have only one minute

"The goal was to put a research ADHD classifier on a small FPGA without changing the model. We
copied the SVC-RBF into integer VHDL and checked it number by number against the original Python
version. That found two genuine bugs — a zero-at-exact-match case and an accumulator that was not
reset between subjects — and both are fixed. A software mirror of the VHDL now matches the golden
model on all 2,146 vectors. We could not finish synthesis, so I have no measured chip numbers and
I won't invent them. This is a research flag, not a diagnosis."
