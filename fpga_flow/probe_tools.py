"""Probe open-source FPGA tool availability for Phase 5.

Research flag only -- never a diagnosis, not a medical device.
"""
import json
import os
import shutil
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "fpga_flow", "tool_probe.json")


def run(exe, args):
    try:
        p = subprocess.run([exe] + args, text=True, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=120)
        return dict(rc=p.returncode, output=p.stdout[:6000])
    except Exception as e:
        return dict(rc=None, error=str(e))


def main():
    exe = {
        "ghdl": shutil.which("ghdl") or os.environ.get("GHDL_PATH", "ghdl"),
        "yosys": shutil.which("yowasp-yosys"),
        "nextpnr-xilinx": shutil.which("nextpnr-xilinx"),
        "nextpnr-ice40": shutil.which("nextpnr-ice40"),
        "gtkwave": shutil.which("gtkwave"),
        "openFPGALoader": shutil.which("openFPGALoader"),
        "python": shutil.which("python"),
    }
    info = {"executables": exe}
    if exe["yosys"]:
        info["yosys_version"] = run(exe["yosys"], ["-V"])
        info["yosys_synth_xilinx"] = run(exe["yosys"], ["-p", "help synth_xilinx"])
    for fn in ("netlist_L1.v", "netlist_L8.v"):
        p = os.path.join(ROOT, "hw", "build", "ghdl", fn)
        if os.path.isfile(p):
            with open(p, encoding="utf-8", errors="replace") as f:
                info[fn] = dict(bytes=os.path.getsize(p), head=f.read(500))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(info, open(OUT, "w"), indent=2)
    for k, v in info.items():
        if k.startswith("netlist"):
            print(k, v["bytes"], "bytes")
        elif k == "executables":
            print("executables:", v)
        elif k == "yosys_synth_xilinx":
            print("synth_xilinx help rc:", v.get("rc"),
                  "first line:", (v.get("output") or "").splitlines()[:1])
        else:
            print(k, str(v)[:300])
    print("OUTPUT:", OUT)


if __name__ == "__main__":
    main()
