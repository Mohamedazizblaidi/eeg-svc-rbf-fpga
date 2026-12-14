"""Phase 5: Xilinx-7 synthesis estimates for real Architectures A and B.

Research flag only -- never a diagnosis, not a medical device.

Important: the pre-existing hw/build/ghdl/netlist_L1.v was generated with the
DEFAULT generic (N_LANES=8), so it is not Architecture A. This script generates
fresh netlists with explicit -gN_LANES=1 and -gN_LANES=8 into fpga_flow/build/
and leaves the original files untouched.
"""
import collections
import json
import os
import re
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "fpga_flow")
BUILD = os.path.join(OUT, "build")
GHDL_BUILD = os.path.join(ROOT, "hw", "build", "ghdl")
GHDL = shutil.which("ghdl") or os.environ.get("GHDL_PATH", "ghdl")
TOP = "svc_rbf_infer"
ARCHES = (("A_L1", 1), ("B_L8", 8))


def clean_netlist(text):
    def lit_bit(m):
        bits, idx = m.group(2), int(m.group(3))
        return "1'b" + (bits[idx] if 0 <= idx < len(bits) else "0")
    text = re.sub(r"(\d+)'b([01]+)\[(\d+)\]", lit_bit, text)
    text = re.sub(r"\(\*\s*rom_style\s*=\s*\"block\"\s*\*\)\s*", "", text, flags=re.I)
    return text


def generate_netlist(name, lanes):
    os.makedirs(BUILD, exist_ok=True)
    p = subprocess.run([GHDL, "--synth", "--std=08", "--out=verilog",
                        f"-gN_LANES={lanes}", TOP], cwd=GHDL_BUILD, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode or "module " not in p.stdout:
        raise SystemExit(f"GHDL synth failed for {name}: {p.stderr[-2000:]}")
    path = os.path.join(BUILD, name + "_netlist.v")
    with open(path, "w", encoding="utf-8") as f:
        f.write(clean_netlist(p.stdout))
    marker = f"svc_controller_Brtl_60_60_{lanes}"
    ok = marker in p.stdout
    print(f"{name}: netlist {path}, explicit lanes marker present = {ok}")
    return path, ok


def synth_one(name, netlist, driver):
    j = os.path.join(BUILD, name + ".json")
    cmds = [
        "read_verilog -sv " + '"' + netlist.replace("\\", "/") + '"',
        f"hierarchy -check -top {TOP}",
        f"synth_xilinx -top {TOP} -family xc7 -json " + '"' + j.replace("\\", "/") + '"',
    ]
    script = "; ".join(cmds)
    started = time.time()
    p = subprocess.run([driver, "-p", script], cwd=ROOT, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    elapsed = time.time() - started
    log = os.path.join(OUT, name + "_synth.log")
    with open(log, "w", encoding="utf-8") as f:
        f.write(f"# fpga_flow/run_synth_xilinx.py --arch {name}\n"
                f"# netlist: {netlist}\n# top: {TOP}\n# family: xc7\n"
                f"# exit: {p.returncode}  elapsed: {elapsed:.1f} s\n"
                f"# command: {script}\n\n" + p.stdout)
    return dict(arch=name, rc=p.returncode, elapsed_s=round(elapsed, 1),
                log=log, json=j, ok=p.returncode == 0 and os.path.isfile(j))


def count_cells(json_path):
    d = json.load(open(json_path, encoding="utf-8"))
    c = collections.Counter()
    for m in d["modules"].values():
        for cell in m.get("cells", {}).values():
            c[cell["type"]] += 1
    return dict(c)


def main():
    yosys = shutil.which("yowasp-yosys")
    if not yosys:
        raise SystemExit("yowasp-yosys not found on PATH")
    results = []
    for name, lanes in ARCHES:
        netlist, marker_ok = generate_netlist(name, lanes)
        r = synth_one(name, netlist, yosys)
        r["explicit_lanes_marker"] = marker_ok
        print(f"{name}: rc={r['rc']} elapsed={r['elapsed_s']}s ok={r['ok']} marker={marker_ok}")
        if r["ok"]:
            r["cells"] = count_cells(r["json"])
            keys = ("LUT1", "LUT2", "LUT3", "LUT4", "LUT5", "LUT6", "MUXF7", "MUXF8",
                    "FDRE", "FDSE", "CARRY4", "DSP48E1", "RAM64M", "RAMB18E1",
                    "RAMB36E1", "IBUF", "OBUF", "BUFG")
            print("  " + str({k: r["cells"].get(k, 0) for k in keys}))
        else:
            print(open(r["log"], encoding="utf-8").read()[-1500:])
        results.append(r)
    summary_results = [
        {**r, "log": os.path.relpath(r["log"], ROOT),
         "json": os.path.relpath(r["json"], ROOT)}
        for r in results
    ]
    json.dump(dict(driver=os.path.basename(yosys), family="xc7", top=TOP,
                   note="netlists regenerated with explicit -gN_LANES; originals untouched",
                   results=summary_results),
              open(os.path.join(OUT, "synth_summary.json"), "w"), indent=2)
    if all(r["ok"] for r in results):
        import csv
        keys = sorted({k for r in results for k in r.get("cells", {})},
                      key=lambda k: (not k.startswith("LUT"), k))
        path = os.path.join(OUT, "xilinx7_estimates.csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["arch"] + keys)
            for r in results:
                w.writerow([r["arch"]] + [r.get("cells", {}).get(k, 0) for k in keys])
        print("CSV:", path)
    print("SUMMARY:", os.path.join(OUT, "synth_summary.json"))
    return 0 if all(r["ok"] and r["explicit_lanes_marker"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
