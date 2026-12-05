"""make_result_figures.py -- build figures from results already on disk.

Research flag only -- never a diagnosis, not a medical device.

No Vivado figures are used. Only:
  * hw/reports/open_source_resource_estimates.csv  (open-source estimates)
  * measured cycle counts from the GHDL simulation logs
"""
import csv
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from rtl_emulator import ROOT  # noqa: E402

FIG = os.path.join(ROOT, "hw", "figures")
REP = os.path.join(ROOT, "hw", "reports")
BUILD = os.path.join(ROOT, "hw", "build", "ghdl")
os.makedirs(FIG, exist_ok=True)


def read_estimates():
    path = os.path.join(REP, "open_source_resource_estimates.csv")
    data = {}
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            data.setdefault(row["architecture"], {})[row["cell_type"]] = int(row["count"])
    return data


def read_latency():
    out = {}
    for arch, lanes in (("A", 1), ("B", 8)):
        path = os.path.join(BUILD, f"ghdl_sim_L{lanes}.log")
        lat = None
        if os.path.exists(path):
            m = re.search(r"LATENCY_MEAN=(\d+)", open(path, encoding="utf-8", errors="ignore").read())
            if m:
                lat = int(m.group(1))
        out[arch] = lat
    return out


def main():
    est = read_estimates()
    lat = read_latency()
    arches = [a for a in ("L1", "L8") if a in est]
    labels = {"L1": "A (1 lane)", "L8": "B (8 lanes)"}

    # 1. total cells (honest: open-source estimate)
    if arches:
        vals = [est[a].get("TOTAL_CELLS", 0) for a in arches]
        fig, ax = plt.subplots(figsize=(6.5, 4))
        bars = ax.bar([labels[a] for a in arches], vals, color=["#4C78A8", "#F58518"])
        ax.bar_label(bars)
        ax.set_ylabel("Cells (top module, local count)")
        ax.set_title("Open-source synthesis estimate\nNOT Vivado figures; includes debug logic")
        ax.grid(axis="y", alpha=0.3)
        fig.tight_layout()
        fig.savefig(os.path.join(FIG, "open_source_cells.png"), dpi=160)
        plt.close(fig)

    # 2. key cell types
    types = ["$_AND_", "$_MUX_", "$_OR_", "$_XOR_", "TOTAL_CELLS"]
    types = [t for t in types if any(t in est[a] for a in arches)]
    if arches and types:
        import numpy as np
        x = np.arange(len(arches))
        w = 0.16
        fig, ax = plt.subplots(figsize=(8, 4.5))
        for i, t in enumerate(types):
            vals = [est[a].get(t, 0) for a in arches]
            ax.bar(x + (i - len(types) / 2) * w, vals, w, label=t)
        ax.set_xticks(x)
        ax.set_xticklabels([labels[a] for a in arches])
        ax.set_ylabel("Cell count")
        ax.set_title("Cell breakdown (open-source estimate)")
        ax.legend(fontsize=8)
        ax.grid(axis="y", alpha=0.3)
        fig.tight_layout()
        fig.savefig(os.path.join(FIG, "open_source_cell_breakdown.png"), dpi=160)
        plt.close(fig)

    # 3. measured latency from simulation
    if lat and all(v is not None for v in lat.values()):
        names = [labels.get(f"L{1 if a=='A' else 8}", a) for a in ("A", "B")]
        us = [lat[a] / 100.0 for a in ("A", "B")]  # 10 ns clock
        fig, ax = plt.subplots(figsize=(6.5, 4))
        bars = ax.bar(names, us, color=["#4C78A8", "#F58518"])
        for b, v in zip(bars, us):
            ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.2f} us", ha="center", va="bottom")
        ax.set_ylabel("Microseconds per vector at 100 MHz target")
        ax.set_title("Measured simulation latency (not a timing sign-off)")
        ax.grid(axis="y", alpha=0.3)
        fig.tight_layout()
        fig.savefig(os.path.join(FIG, "simulated_latency.png"), dpi=160)
        plt.close(fig)

    print(f"FIGURES: written to {FIG}")
    return 0


if __name__ == "__main__":
    main()
