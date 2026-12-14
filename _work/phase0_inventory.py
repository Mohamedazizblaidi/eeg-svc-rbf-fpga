"""Phase 0 inventory of the deployed fixed-point gamma constant.

Research flag only -- never a diagnosis, not a medical device.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VEC = os.path.join(ROOT, "hw", "vectors")
OUT = os.path.join(ROOT, "_work", "phase0_inventory.txt")


def main():
    with open(os.path.join(VEC, "formats.json"), encoding="utf-8") as f:
        fmt = json.load(f)
    gamma_mult = int(fmt["gamma_mult"])
    shift_t = int(fmt["shift_t"])
    gamma = 0.004335
    hits = [k for k in range(41) if round(gamma * (2 ** k)) == gamma_mult]
    lines = [
        "CONSTANT 4546 (gamma source: ml_project/reports/final_report.md section 11)",
        f"gamma={gamma} gamma_mult={gamma_mult} shift_t={shift_t} "
        f"t_frac={fmt['t_frac']} d2_frac={fmt['d2_frac']}",
        "k_values_where_round_gamma_2k_equals_4546=" + repr(hits),
    ]
    for k in hits:
        lines.append(f"  gamma*2^{k}={gamma * 2**k:.9f} round={round(gamma * 2**k)}")
    lines.append(f"check: d2_frac - t_frac = {fmt['d2_frac']} - {fmt['t_frac']} = "
                 f"{fmt['d2_frac'] - fmt['t_frac']} (shift of 2**10 between d2 and t scaling)")

    for line in lines:
        print(line)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"RAW OUTPUT: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
