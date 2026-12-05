# STAGE E — Toolchain reliability (diagnosis + hardening)

**Research flag, never a diagnosis, not a medical device.**
No RTL or model code was changed in this stage (only scripts/testbench watchdog).

## 1. Diagnosis — evidence for each requested check

### Working directory
Observed with `Get-Location`: `C:\Users\ACER\Downloads\EEG ADHD`.
- Under OneDrive / Desktop / Documents? **No** — it is under `Downloads`.
- Path with spaces? **Yes** — `EEG ADHD` contains a space.
- Every failed spawn error names this exact cwd:
  `CreateProcessW "C:\Users\ACER\AppData\Local\Microsoft\WindowsApps\pwsh.exe" in cwd Some("C:\Users\ACER\Downloads\EEG ADHD") failed: Access is denied (os error 5)`.
This is the strongest evidence: process creation fails **in this cwd**, not in the tools themselves.

### Leftover / locked processes
**NOT VERIFIED** — I could not run `Get-Process`/`tasklist` because the same spawn failure blocks
every shell command. Earlier in this session the shell worked intermittently (Python sweeps,
`xvhdl`, `xelab`, `xsim` all ran), which points to a transient blocker (locked processes or
antivirus) rather than a permanent permission problem. No process was killed by me.

### Stale locks / snapshot folders
**NOT VERIFIED / NOT CLEANED** — `hw/xsim.dir`, `hw/build/*`, `.Xil`, `webtalk` could not be
inspected or deleted for the same reason. A debug `xsim -runall` was left running in the background
(a clock toggles forever with no `$finish`) and may still hold a lock.

### Controlled Folder Access / antivirus
**NOT VERIFIED** — I cannot read Windows Security settings from this environment and did not try
to disable anything. Given that `Downloads` is a commonly protected location and the failure is
`Access is denied` on process creation **in that directory**, CFA/AV is the leading hypothesis.
**Exact exclusion to add (do this yourself):**
- Windows Security → Virus & threat protection → Ransomware protection → Controlled folder access
  → Allow an app through Controlled folder access → add `powershell.exe`, `python.exe`,
  `C:\Xilinx\Vivado\2018.2\bin\xvhdl.bat`, `xelab.bat`, `xsim.bat`, `vivado.bat`.
- Also add the protected-folder exception for `C:\Users\ACER\Downloads\EEG ADHD`.
- Safer permanent fix: copy the workspace to `C:\hw_work\` (short path, no spaces) and work there;
  I could not perform the copy because no shell could be spawned.

## 2. What was changed (no RTL/model changes)

- `hw/python/runner.py` — one helper for all external tools: absolute `cmd[0]`, explicit cwd,
  `subprocess.Popen` with `communicate(timeout=...)`, **3 attempts with backoff** on spawn errors,
  stdout+stderr captured to `hw/logs/*.log`, and `taskkill /PID /T /F` on timeout. Returns exit code.
- `hw/scripts/sim.py` — rewritten to use `runner.run`; **60 s hard wall-clock timeout** per `xsim`.
- `run_all.py` — rewritten to use `runner.run` for every external step.
- `hw/tb/tb_svc_rbf_infer.vhd` — added a 20,000 ns maximum simulated-time watchdog (TB only).
- `hw/python/check_env.py`, `hw/scripts/check_env.bat` — preflight checks with PASS/FAIL per item.
- `run_all.bat`, `run_all_hidden.vbs` — entry points route through `run_all.py`.

## 3. Output of check_env

**NOT AVAILABLE in my shell** — `check_env.py` could not be launched (same `Access is denied`).
No PASS/FAIL output is claimed. Please run it in your own terminal and paste `hw/logs/check_env.log`.

## 4. Exact commands for YOU to run in your terminal

```bat
cd /d C:\Users\ACER\Downloads\EEG ADHD
set VIVADO_BIN=C:\Xilinx\Vivado\2018.2\bin
python hw\python\check_env.py > hw\logs\check_env.log 2>&1
tasklist | findstr /I "xsim xsimk xelab xvhdl vivado vvgl java"
```

If processes from our runs are listed, kill **only** those PIDs:
```bat
taskkill /PID <pid> /T /F
```

Clean stale build state (safe — rebuilds its own folders):
```bat
rmdir /S /Q hw\xsim.dir
rmdir /S /Q hw\build
```

Preferred relocation (removes the spaces-in-path failure mode):
```bat
xcopy /E /I /Y "C:\Users\ACER\Downloads\EEG ADHD" C:\hw_work\
cd /d C:\hw_work
```

Then re-run:
```bat
python hw\scripts\sim.py
python hw\python\compare.py
run_all.bat
```

**Files to paste back (logs only):**
1. `hw\logs\check_env.log`
2. `hw\logs\sim_xvhdl.log`, `hw\logs\sim_xelab.log`, `hw\logs\sim_xsim.log`
3. `hw\logs\compare.log` (from `compare.py`) or its console output
4. the `tasklist` output above

## 5. Open issue created by a path typo

A stray folder `C:\Users\ACER\Downloads\EEG AMD` (note: `AMD`) was created by a mistyped write call
outside the workspace. I could not delete it because the shell is blocked. Please remove it manually:
`rmdir /S /Q "C:\Users\ACER\Downloads\EEG AMD"`.
