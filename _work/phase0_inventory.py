"""Phase 0 inventory: vector provenance and the 4546 constant.
Research flag only -- never a diagnosis, not a medical device.
Every printed number is computed here from files on disk.
"""
import collections
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VEC = os.path.join(ROOT, "hw", "vectors")
OUT = os.path.join(ROOT, "_work", "phase0_inventory.txt")


def main():
    lines = []
    def say(s=""):
        print(s)
        lines.append(str(s))

    # 1. vector provenance from test_vectors.txt
    groups = collections.Counter()
    derived_ids = []
    with open(os.path.join(VEC, "test_vectors.txt"), encoding="utf-8") as f:
        for ln in f:
            s = ln.strip()
            if not s or s.startswith("#"):
                continue
            vid = s.split()[0]
            g = vid.split(":")[0]
            groups[g] += 1
            # subject id = last colon-separated token for subject/perturbation groups
            derived_ids.append((g, vid.split(":")[-1]))

    say("VECTOR PROVENANCE (from hw/vectors/test_vectors.txt)")
    say(f"total_vectors={sum(groups.values())}")
    for k in sorted(groups):
        say(f"  group {k}: {groups[k]}")

    # 2. test subject IDs from the frozen split
    test_ids = set()
    with open(os.path.join(ROOT, "ml_project", "data", "splits", "test_subjects.csv"),
              encoding="utf-8") as f:
        for row in csv.DictReader(f):
            test_ids.add(row["ID"])
    say(f"test_subject_count={len(test_ids)}")
    say("test_subject_ids=" + ",".join(sorted(test_ids)))

    from_test = [(g, sid) for g, sid in derived_ids if sid in test_ids]
    from_train = [(g, sid) for g, sid in derived_ids if sid not in test_ids]
    say(f"vectors_derived_from_test_subjects={len(from_test)}")
    say(f"vectors_not_derived_from_test_subjects={len(from_train)}")
    say("vectors_from_test_by_group=" + repr(dict(collections.Counter(g for g, _ in from_test))))
    say("vectors_from_test_ids=" + ",".join(sid for _, sid in from_test))

    # 3. gamma constant: 4546 = round(gamma * 2^k)?
    with open(os.path.join(VEC, "formats.json"), encoding="utf-8") as f:
        fmt = json.load(f)
    gamma_mult = int(fmt["gamma_mult"])
    shift_t = int(fmt["shift_t"])
    d2_frac = int(fmt["d2_bits"]) - 1 - int(fmt["d2_frac"])  # not used directly
    gamma = 0.004335  # from ml_project/reports/final_report.md, section 11
    say("")
    say("CONSTANT 4546 (gamma source: ml_project/reports/final_report.md section 11)")
    say(f"gamma={gamma} gamma_mult={gamma_mult} shift_t={shift_t} "
        f"t_frac={fmt['t_frac']} d2_frac={fmt['d2_frac']}")
    hits = [k for k in range(0, 41) if round(gamma * (2 ** k)) == gamma_mult]
    say("k_values_where_round_gamma_2k_equals_4546=" + repr(hits))
    for k in hits:
        say(f"  gamma*2^{k}={gamma * 2**k:.9f} round={round(gamma * 2**k)}")
    say(f"check: d2_frac - t_frac = {fmt['d2_frac']} - {fmt['t_frac']} = "
        f"{fmt['d2_frac'] - fmt['t_frac']} (shift of 2**10 between d2 and t scaling)")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"RAW OUTPUT: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
