"""Phase 0 tool versions. Saves raw output to _work/phase0_versions.txt."""
import importlib
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "_work", "phase0_versions.txt")
lines = []


def say(s=""):
    print(s)
    lines.append(str(s))


def cmd(name, args):
    p = shutil.which(args[0])
    if p is None and len(args) > 1 and os.path.isfile(args[0]):
        p = args[0]
    if p is None:
        say(f"{name}: NOT FOUND ({args[0]})")
        return
    r = subprocess.run(args, text=True, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT)
    say(f"{name}: path={p}")
    say(r.stdout.strip()[:1500])


say(f"python={sys.version.replace(chr(10), ' ')}")
for mod in ("numpy", "pandas", "scipy", "sklearn", "matplotlib", "streamlit", "reportlab", "pptx"):
    try:
        m = importlib.import_module(mod)
        say(f"{mod}={getattr(m, '__version__', 'unknown')}")
    except Exception as e:
        say(f"{mod}=MISSING ({type(e).__name__})")

cmd("ghdl", [shutil.which("ghdl") or os.environ.get("GHDL_PATH", "ghdl"),
             "--version"])
cmd("yosys", ["yowasp-yosys", "-V"])
cmd("nextpnr-xilinx", ["nextpnr-xilinx", "--version"])
cmd("openFPGALoader", ["openFPGALoader", "--version"])
cmd("pdflatex", ["pdflatex", "--version"])

joblib = os.path.join(ROOT, "ml_project", "model.joblib")
if not os.path.exists(joblib):
    for root, dirs, files in os.walk(os.path.join(ROOT, "ml_project")):
        for f in files:
            if f.endswith(".joblib"):
                joblib = os.path.join(root, f)
                break
say(f"model_joblib_path={joblib} exists={os.path.exists(joblib)}")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print(f"RAW OUTPUT: {OUT}")
