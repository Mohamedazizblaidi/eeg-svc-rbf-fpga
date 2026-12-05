"""Count Xilinx-7 primitive cells weighted by instance multiplicity.

Yosys JSON stores each mapped module once; a module instantiated 8 times must have its primitive
counts multiplied by 8. This script walks the instance tree from `svc_rbf_infer` and writes
corrected totals. Research flag only -- never a diagnosis, not a medical device.
"""
import collections
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "fpga_flow")
TOP = "svc_rbf_infer"
PRIM = re.compile(r"^(LUT[1-6]|MUXF[78]|FDRE|FDSE|FDCE|FDPE|CARRY4|DSP48E1|RAM64M|"
                  r"RAMB18E1|RAMB36E1|IBUF|OBUF|BUFG|INV)$")


def weighted(name):
    d = json.load(open(os.path.join(OUT, "build", name + ".json"), encoding="utf-8"))
    mods = d["modules"]
    prim = {m: collections.Counter() for m in mods}
    children = {m: collections.Counter() for m in mods}
    for mn, m in mods.items():
        for c in m.get("cells", {}).values():
            t = c["type"]
            if PRIM.match(t):
                prim[mn][t] += 1
            elif t in mods:
                children[mn][t] += 1
    occ = collections.Counter()
    def walk(m, n):
        if n == 0:
            return
        occ[m] += n
        for child, k in children[m].items():
            walk(child, n * k)
    walk(TOP, 1)
    total = collections.Counter()
    for m, n in occ.items():
        for t, k in prim[m].items():
            total[t] += k * n
    return total, dict(occ)


def main():
    import csv
    rows = []
    for name in ("A_L1", "B_L8"):
        total, occ = weighted(name)
        print(name, "module occurrences:", occ)
        print(name, "weighted primitives:", dict(sorted(total.items())))
        rows.append((name, total))
    keys = sorted(set().union(*[set(t) for _, t in rows]))
    path = os.path.join(OUT, "xilinx7_weighted_estimates.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["arch"] + keys + ["TOTAL_PRIMITIVES"])
        for name, t in rows:
            w.writerow([name] + [t.get(k, 0) for k in keys] + [sum(t.values())])
    print("CSV:", path)


if __name__ == "__main__":
    main()
