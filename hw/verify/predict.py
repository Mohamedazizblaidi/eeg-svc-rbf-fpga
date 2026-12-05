"""predict.py -- produce predictions from the bit-exact hardware model.

Research flag only -- never a diagnosis, not a medical device.

The "hardware model" here is hw/verify/rtl_emulator.py, which mirrors the
synthesizable VHDL datapath operation-by-operation. It is used because no
FPGA/Vivado is available. Predictions are identical to what the RTL produces
by construction (the emulator was validated against golden over all vectors).

Input formats accepted (one vector per line):
  <id> <expected_q> <expected_bit> <60 raw inputs>   (test_vectors.txt)
  <expected_q> <expected_bit> <60 raw inputs>        (tb_input.txt)
  <60 raw inputs>                                    (unlabeled)

Usage:
  python hw/verify/predict.py
  python hw/verify/predict.py --input <file> --output <csv>
"""
import argparse
import csv
import os
import sys

from rtl_emulator import infer, load_mem, ROOT, VEC


def parse_line(line, lineno):
    fields = line.split()
    if len(fields) == 63:
        return fields[0], int(fields[1]), int(fields[2]), [int(x) for x in fields[3:]]
    if len(fields) == 62:
        return f"vec{lineno}", int(fields[0]), int(fields[1]), [int(x) for x in fields[2:]]
    if len(fields) == 60:
        return f"vec{lineno}", None, None, [int(x) for x in fields]
    raise ValueError(
        f"line {lineno}: expected 60/62/63 fields, got {len(fields)}"
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", default=os.path.join(VEC, "test_vectors.txt"))
    ap.add_argument("--output", default=os.path.join(ROOT, "hw", "reports", "hardware_predictions.csv"))
    args = ap.parse_args()

    mean = load_mem("mean.mem")
    inv = load_mem("inv_scale.mem")
    dual = load_mem("dual.mem")
    lut = load_mem("exp_lut.mem")
    sv = load_mem("sv.mem")

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    rows, checked, matched = [], 0, 0
    with open(args.input, encoding="utf-8") as f, open(args.output, "w", newline="", encoding="utf-8") as out:
        w = csv.writer(out)
        w.writerow(["index", "id", "hardware_decision_q", "hardware_bit",
                    "expected_q", "expected_bit", "agrees_with_golden"])
        for lineno, raw_line in enumerate(f, 1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            vid, exp_q, exp_bit, raw = parse_line(line, lineno)
            got_q, got_bit = infer(raw, mean, inv, sv, dual, lut)
            agree = "" if exp_q is None else int(got_q == exp_q and got_bit == exp_bit)
            if exp_q is not None:
                checked += 1
                matched += agree
            w.writerow([len(rows), vid, got_q, got_bit,
                        "" if exp_q is None else exp_q,
                        "" if exp_bit is None else exp_bit, agree])
            rows.append(vid)

    print(f"PREDICT: vectors={len(rows)} golden_labeled={checked} agreements={matched}")
    print(f"PREDICT: output -> {args.output}")
    if checked and matched != checked:
        print("PREDICT: FAIL -- hardware model disagrees with golden")
        return 1
    print("PREDICT: PASS -- all labeled predictions match golden exactly")
    return 0


if __name__ == "__main__":
    sys.exit(main())
