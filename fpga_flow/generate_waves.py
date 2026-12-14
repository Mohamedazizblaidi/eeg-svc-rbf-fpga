"""Generate representative GHDL waveforms and convert them to compact FST with GTKWave tools.

Research flag only -- never a diagnosis, not a medical device.
The VCD files are temporary; only FST files and a manifest are kept.
"""
import json
import os
import shlex
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "fpga_flow")
WORK = os.path.join(OUT, "wave_gen_work")
WAVES = os.path.join(OUT, "waves")
GHDL = shutil.which("ghdl") or os.environ.get("GHDL_PATH", "ghdl")
RTL = os.path.join(ROOT, "hw", "rtl")
TB = os.path.join(ROOT, "hw", "tb")
VEC = os.path.join(ROOT, "tb_extra", "vectors")
RTL_FILES = ["weights_pkg.vhd", "coef_mac.vhd", "controller.vhd", "exp_lut.vhd",
             "scaler_stage.vhd", "sq_dist_mac.vhd", "svc_rbf_infer.vhd", "top_uart.vhd"]
GTKWAVE_ROOT = os.environ.get(
    "GTKWAVE_ROOT", os.path.join(os.path.expanduser("~"), "gtkwave_pkg"))

CASES = [
    ("edge_allzero_B_L8", "edge.txt", [0], 8, 200),
    ("edge_alternating_A_L1", "edge.txt", [3], 1, 200),
    ("edge_alternating_B_L8", "edge.txt", [3], 8, 200),
    ("random_A_L1", "random5000.txt", [0], 1, 200),
    ("random_B_L8", "random5000.txt", [0], 8, 200),
    ("saturation_B_L8", "sat1000.txt", [0], 8, 200),
    ("multivector_B_L8", "edge.txt", [0, 1, 2], 8, 500),
]


def wsl_path(p):
    p = p.replace("\\", "/")
    if len(p) > 1 and p[1] == ":":
        p = "/mnt/" + p[0].lower() + p[2:]
    return p


def to_fst(vcd, fst):
    root = wsl_path(GTKWAVE_ROOT)
    cmd = (f"cd {shlex.quote(root)} && "
           f"export LD_LIBRARY_PATH={shlex.quote(root + '/root/usr/lib/x86_64-linux-gnu')} "
           f"GSETTINGS_SCHEMA_DIR={shlex.quote(root + '/root/usr/share/glib-2.0/schemas')} && "
           f"./root/usr/bin/vcd2fst {shlex.quote(wsl_path(vcd))} "
           f"{shlex.quote(wsl_path(fst))}")
    p = subprocess.run(["wsl", "-e", "bash", "-lc", cmd], text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return p.returncode, p.stdout[-1000:]


def main():
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(WAVES, exist_ok=True)
    for fn in RTL_FILES + ["tb_svc_rbf_infer.vhd"]:
        base = RTL if fn in RTL_FILES else TB
        shutil.copy(os.path.join(base, fn), os.path.join(WORK, fn))
    for fn in RTL_FILES + ["tb_svc_rbf_infer.vhd"]:
        p = subprocess.run([GHDL, "-a", "--std=08", fn], cwd=WORK, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if p.returncode:
            print("ANALYZE FAIL", fn, p.stdout[-1000:]); return 1

    manifest = []
    for name, vecfile, indices, lanes, stop_us in CASES:
        lines = [ln for ln in open(os.path.join(VEC, vecfile), encoding="utf-8")
                 if ln.strip() and not ln.startswith("#")]
        chosen = [lines[i] for i in indices]
        vfile = os.path.join(WORK, name + "_vectors.txt")
        with open(vfile, "w", encoding="utf-8") as f:
            f.writelines(chosen)
        wrapper = os.path.join(WORK, "tb_wave.vhd")
        with open(wrapper, "w", encoding="utf-8") as f:
            f.write(f"""library ieee;
use ieee.std_logic_1164.all;
entity tb_wave is end entity;
architecture sim of tb_wave is
begin
  uut : entity work.tb_svc_rbf_infer
    generic map (N_LANES_G => {lanes}, N_FEATURES_G => 60, N_SV_G => 60,
      N_VECTORS_G => {len(chosen)}, CLK_NS => 10.0,
      VEC_FILE => "{os.path.basename(vfile)}",
      OUT_FILE => "out.txt", STATUS_FILE => "status.txt",
      REPORT_FSM => false, DEBUG_TAPS => false);
end architecture;
""")
        p = subprocess.run([GHDL, "-a", "--std=08", "tb_wave.vhd"], cwd=WORK, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if p.returncode:
            print("WRAPPER FAIL", name, p.stdout[-1000:]); return 1
        vcd = os.path.join(WAVES, name + ".vcd")
        fst = os.path.join(WAVES, name + ".fst")
        stp = os.path.join(WORK, "status.txt")
        if os.path.exists(stp):
            os.remove(stp)
        r = subprocess.run([GHDL, "-r", "--std=08", "tb_wave", f"--stop-time={stop_us}us",
                            "--vcd=" + vcd.replace("\\", "/"), "--assert-level=error"],
                           cwd=WORK, text=True, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT)
        status = open(stp, encoding="utf-8").read().strip() if os.path.exists(stp) else "NO_STATUS"
        entry = dict(name=name, source=vecfile, vector_indices=indices, lanes=lanes,
                     vectors=len(chosen), stop_us=stop_us, status=status, rc=r.returncode,
                     vcd_bytes=os.path.getsize(vcd) if os.path.exists(vcd) else 0)
        if status.startswith("PASS") and os.path.exists(vcd):
            frc, fout = to_fst(vcd, fst)
            entry["fst_rc"] = frc
            entry["fst_bytes"] = os.path.getsize(fst) if os.path.exists(fst) else 0
            if frc == 0 and entry["fst_bytes"] > 0:
                os.remove(vcd)
                entry["vcd_deleted_after_conversion"] = True
            else:
                entry["fst_output"] = fout
        manifest.append(entry)
        print(f"{name}: {status} VCD={entry['vcd_bytes']} FST={entry.get('fst_bytes', 0)}")
        if not status.startswith("PASS"):
            print(r.stdout[-1500:])
    json.dump(dict(ghdl=os.path.basename(GHDL),
                   toolkit="GTKWave 3.3.116 vcd2fst in WSL2", cases=manifest),
              open(os.path.join(WAVES, "manifest.json"), "w"), indent=2)
    with open(os.path.join(WAVES, "README.md"), "w", encoding="utf-8") as f:
        f.write("# Phase 5 waveforms\n\nResearch flag only. Never a diagnosis, not a medical device.\n\n")
        f.write("Generated by `fpga_flow/generate_waves.py` from GHDL `--vcd` runs, then converted\n")
        f.write("from deterministic synthetic edge, random, and saturation inputs only.\n")
        f.write("to FST with GTKWave's `vcd2fst`. VCD originals were deleted after verified\n")
        f.write("conversion to save storage; regenerate with the script if needed.\n\n")
        f.write("| File | Vectors | Lanes | Source indices | Status | FST bytes |\n|---|---:|---:|---|---|---:|\n")
        for e in manifest:
            f.write(f"| {e['name']}.fst | {e['vectors']} | {e['lanes']} | "
                    f"{e['vector_indices']} | {e['status']} | {e.get('fst_bytes', 0)} |\n")
        f.write("\nOpen from Windows with `fpga_flow\\open_wave.cmd` (opens `edge_wave.fst`) or\n")
        f.write("`bash fpga_flow/open_wave.sh <path>`. Useful signals: `clk`, `rst`, `in_valid`,\n")
        f.write("`in_ready`, `in_data`, `out_valid`, `out_decision_value`, `out_decision`,\n")
        f.write("`dbg_state`. These are simulation artifacts, not hardware evidence.\n")
    print("MANIFEST:", os.path.join(WAVES, "manifest.json"))
    return 0 if all(str(e["status"]).startswith("PASS") and e.get("fst_bytes", 0) > 0
                    for e in manifest) else 1


if __name__ == "__main__":
    sys.exit(main())
