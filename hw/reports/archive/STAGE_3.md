# STAGE 3 fix — IDLE timeout diagnosis (NOT YET VERIFIED BY SIMULATION)

**Research flag, never a diagnosis, not a medical device.**
I cannot run simulations in this session: every shell/terminal process spawn fails with
`Access is denied (os error 5)` for `pwsh.exe` in cwd `C:\Users\ACER\Downloads\EEG ADHD`.
Therefore **no PASS and no "0 mismatches" is claimed**. Commands for you are at the end.

## 1. Smoke test written first (as instructed)

`hw/tb/tb_smoke.vhd` — no file I/O. Hard-codes the first vector of `test_vectors.txt`
(`subj:v10p`, expected decision 16813527, bit 1), resets 5 cycles, sends 60 values with
`in_valid` high 1 ns after each rising edge, `in_last` on feature 59, prints every FSM state
change plus `in_valid`, `in_ready`, `in_last`, `error_partial`, cycle count, and has a 30,000 ns
watchdog that reports state/cycle/error_partial and ends with FAILURE. Also asserts no U/X after
reset. It prints `PASS SMOKE` only if both expected values match.

## 2. Usual causes — checked against the code (evidence, not speculation)

### (a) TB driving/sampling race — FOUND, FIXED
Old code: `wait until (in_ready='1' and rising_edge(clk));` then assigned `in_valid <= '1'` at the
same simulation time (delta after the edge), and deasserted after the *next* edge. This couples
the ready check and the clock edge in one wait expression and leaves the controller sampling a
pulse that is only one delta old. New code (tb_svc_rbf_infer.vhd):
```
wait until rising_edge(clk);          -- sample only at the edge
assert in_ready = '1' ...;
wait for 1 ns;                         -- drive shortly AFTER the edge
in_data <= ...; in_valid <= '1'; in_last <= ...;
wait until rising_edge(clk);           -- core samples here
in_valid <= '0'; in_last <= '0';
```
The smoke TB uses the same timing.

### (b) FSM transition conditions — table vs RTL (evidence)
| State | Exit condition in RTL | Risk |
|---|---|---|
| IDLE | `in_valid='1'` → LOAD | none (no in_ready dependency) |
| LOAD | `in_last='1'` AND `f_cnt /= 59` → **discard, state<=IDLE, error_partial=1** | **primary suspect**: one missed `in_valid` pulse makes `f_cnt<59` at `in_last`, so the core silently returns to IDLE with no output |
| LOAD | `f_cnt=59` AND `in_last='1'` → SCALE | correct path |
| SCALE | `f_cnt=60` → SV_LOOP | correct (61 cycles incl. scaler pipeline) |
| SV_LOOP | `g_cnt=G-1` → EXP | correct |
| EXP / ACC | EXP→ACC; ACC→SV_LOOP or FINISH | correct |
| FINISH | `out_valid<='1'; state<=IDLE` | single-cycle pulse; TB waits for it |

The earlier timeout log reported `busy='0' ready='1'` (= IDLE) and no `out_valid`. That is
consistent with the LOAD discard path above. The debug port `dbg_state` and `error_partial` were
added to the timeout report so the next run will show whether `error_partial` fired.

### (c) Reset polarity / U or X — CHECKED IN CODE
Reset is synchronous active-high; core initialises `state=IDLE`, counters 0, `out_valid=0`.
Smoke TB asserts no U/X on `ov, ir, ep` after 5 reset cycles. Result pending simulation.

### (d) Buffer write counter / last-feature condition — CHECKED
Generic `N_FEATURES=60` in both weights_pkg and top; `f_cnt` range 0..60; LOAD discards when
`in_last` arrives with `f_cnt /= 59`; TB asserts `in_last` only at `j=59`. With the corrected
drive timing, 60 accepted pulses yield `f_cnt=59` at `j=59`. To be confirmed by smoke log.

### (e) Testbench file handling — ALREADY FIXED EARLIER, re-checked
`tb_input.txt` (numeric fields) is opened with relative path `vectors/tb_input.txt`, which resolves
from the xsim run cwd = `hw/`. Confirmed earlier: when the path was wrong, xsim reported
`File ../vectors/tb_input.txt could not be opened` and failed loudly — so a missing file is not
silent. The smoke test deliberately removes file I/O entirely to isolate the core.

### (f) Generics / ROM constants mismatch — TO BE PRINTED BY SIM
`weights_pkg.vhd` is regenerated from Stage 1 and copied by `sim.py`. Add to the smoke/main TB
(or xsim Tcl) prints of `n_SV`, first SV row, first dual, first LUT entries and compare with
`formats.json` / `.mem`. Not yet executed.

## 3. Fixes applied (no model change; RTL debug port + TB fixes only)

| File | Diff summary |
|---|---|
| `hw/rtl/controller.vhd` | added `dbg_state : out integer range 0 to 6`; `dbg_state <= state_t'pos(state)` |
| `hw/rtl/svc_rbf_infer.vhd` | added `dbg_state` port, forwarded to controller |
| `hw/tb/tb_svc_rbf_infer.vhd` | explicit edge-then-1ns drive; timeout report now includes `error_partial`, `dbg_state`, vector index; FSM state monitor; 20,000 ns watchdog |
| `hw/tb/tb_smoke.vhd` | NEW hard-coded single-vector smoke test with full tracing |
| `hw/tb/tb_stress.vhd`, `tb_debug.vhd` | positional port maps updated for the new port |
| `hw/scripts/sim.py` | uses `runner.py`, 60 s hard timeout per simulation |

## 4. VHDL-2008 features relied upon (xsim 2018.2)

`--2008` mode is used. We rely on: unconstrained `line`/textio (VHDL-93 subset), integer ports,
`std_logic'image` / `integer'image`, `'pos` on a locally declared enum, and named port maps.
Features that **failed** on xsim 2018.2 and were removed: `endline()` from std.textio, conditional
signal assignment inside a process, `to_integer()` on a single `std_logic`, unconstrained
aggregates with non-static choices, and hierarchical direct signal references (replaced by the
`dbg_state` port). These are all proven by the compile/xsim logs in `hw/logs/sim.log`.

## 5. Verification-setup fixes (latest turn, no simulation run)

### Watchdogs derived from generics (no hard-coded ns)
Both TBs compute, from `N_LANES`, `N_FEATURES`, `N_SV`, `CLK_NS`:
```
G           = ceil(N_FEATURES / N_LANES)
CYC_PER_VEC = 1 + N_FEATURES + (N_FEATURES+1) + N_SV*(G+2) + 1   -- STAGE_2.md budget
CYC_TOTAL   = N_VECTORS * CYC_PER_VEC + N_VECTORS*7 + 100          -- gap allowance
watchdog_ns = 3 * CYC_TOTAL * CLK_NS
```
Both TBs print `BUDGET ... cycles/vector ... watchdog=...` at the start of the simulation.
The per-vector out_valid wait is `3 * CYC_PER_VEC * CLK_NS`, also derived.

### Driver process (handshake-only advance — exactly as implemented)
```vhdl
-- handshake-driven: advance ONLY when in_valid AND in_ready are both '1'
-- at a rising edge. Never advance on a fixed schedule.
for j in 0 to N_FEATURES_G-1 loop
  wait until (in_ready = '1' and rising_edge(clk));  -- wait for ready at edge
  wait for 1 ns;                                     -- drive after the edge
  in_data <= to_signed(rv, 24);
  in_valid <= '1';
  if j = N_FEATURES_G-1 then in_last <= '1'; else in_last <= '0'; end if;
  wait until (in_valid = '1' and in_ready = '1' and rising_edge(clk)); -- acceptance
  in_valid <= '0'; in_last <= '0';
end loop;
assert err_count = 0 report "error_partial fired on correctly framed vector" severity failure;
```
A cycle with `in_ready='0'` can never drop a feature, so the `f_cnt /= 59` discard path cannot be
reproduced by TB scheduling.

### error_partial is no longer silent
`svc_rbf_infer` now exposes `err_count` (sticky count of `error_partial` pulses). Both TBs assert
`err_count = 0` in **three** places: (1) after the last feature is accepted, (2) when `out_valid`
arrives, and (3) at the end of simulation. Reason for (2) and (3): `error_partial` is registered
into `err_count` on a clock edge, so a pulse can be captured on the **same edge that asserts
out_valid**, i.e. after check (1) has already executed. The earlier check alone can therefore
miss a late registered pulse. All timeout/watchdog reports also print `err_count`.

### Smoke constants generated, never stale
`hw/python/gen_smoke.py` reads the first vector of `hw/vectors/test_vectors.txt` and writes
`hw/tb/smoke_consts_pkg.vhd` plus `hw/vectors/smoke_expected.txt`. `sim.py` runs it **before every
smoke run** (before compilation) and prints `SMOKE GENERATED expected_dec/expected_bit: ...` into
the log. `tb_smoke.vhd` now uses `work.smoke_consts_pkg.all` and has no hard-coded vector.

### Quick speed is simulation time only
`sim.py` records `quick_sim_dt` from `simulate()`, which times only the `xsim` invocation;
`xvhdl` (`compile_all`) and `xelab` (`elaborate`) are excluded. The full-tier estimate uses
`quick_sim_dt` and prints that provenance explicitly before starting.

### Three test tiers in sim.py
- `python hw/scripts/sim.py smoke` — `tb_smoke` only, 60 s wall timeout.
- `python hw/scripts/sim.py quick` — first 20 vectors + the 5 closest to the decision boundary
  (by |decision value|), 300 s wall timeout; writes `vectors/quick_index.txt` and
  `vectors/tb_input_quick.txt`; records measured speed in `hw/logs/sim_quick_speed.txt`.
- `python hw/scripts/sim.py full` — all vectors, wall timeout estimated from measured quick speed
  (`estimate = quick_dt * n/20 * 3`, printed before starting), split into 250-vector chunks run
  sequentially, outputs merged into `hw/build/sim_out.txt`; writes `vectors/full_index.txt`.

`compare.py <tier>` compares only the vectors that tier ran (smoke uses the hard-coded expected
value; quick/full use their index files) and prints the first failing index with expected/actual.

### logs folder
`check_env.bat`, `run_all.bat`, `run_vivado.bat` and all Python entry points create `hw\logs`
before any redirection, so `> hw\logs\...` never fails.

### check_env version checks and sim verdict
`check_env.py` now decides tool PASS/FAIL from the **captured output** (`Vivado` + `2018.2`, or
`Simulator` for xsim) and logs the exact return code and output beside each result — the `.bat`
wrapper's non-zero exit code can no longer turn a valid `-version` print into a FAIL. `sim.py`
scans a fresh `sim_xsim.log` for the testbench verdict (`PASS SMOKE` / `PASS: bit-exact` /
`FAIL` / `MISMATCH` / `TIMEOUT`) and only falls back to the exit code when no verdict is printed;
`compare.py` remains the final authority on mismatches. An exit-code-only check can no longer
turn a PASS into a FAIL or a FAIL into a PASS.

## 6. Exact final commands for YOU (my shell still cannot spawn processes)

```bat
cd /d "C:\Users\ACER\Downloads\EEG ADHD"
set VIVADO_BIN=C:\Xilinx\Vivado\2018.2\bin
hw\scripts\check_env.bat
python hw\scripts\sim.py smoke   > hw\logs\sim_smoke.log 2>&1
python hw\python\compare.py smoke > hw\logs\compare_smoke.log 2>&1
python hw\scripts\sim.py quick   > hw\logs\sim_quick.log 2>&1
python hw\python\compare.py quick > hw\logs\compare_quick.log 2>&1
python hw\scripts\sim.py full    > hw\logs\sim_full.log 2>&1
python hw\python\compare.py full > hw\logs\compare_full.log 2>&1
```

Paste back **logs only**: `check_env.log`, `sim_xvhdl.log`, `sim_xelab.log`, `sim_xsim.log`,
`sim_smoke.log`, `compare_smoke.log`, `sim_quick.log`, `compare_quick.log`, `sim_full.log`,
`compare_full.log`. Include the `STATE=`, `BUDGET`, `FED 60 features`, `PASS SMOKE`/`FAIL SMOKE`
lines and any timeout line with `error_partial=` and `fsm_state=`.

## 7. Static compile audit (all testbenches, no simulation run)

Found and fixed two undeclared-identifier errors of the same class:
- `tb_smoke.vhd`: assertions referenced `err_count` while the signal is `err_cnt` → fixed.
- `tb_svc_rbf_infer.vhd`: watchdog report referenced `err_cnt` while the signal is `err_count` → fixed.
Also fixed `tb_stress.vhd`: VHDL-2008 sequential conditional assignment `when/else` inside a
process (unsupported by xsim 2018.2 elaboration) → replaced with `if/else`, and connected the
sticky `err_count` port to check shortened vectors.

Added `python hw/scripts/sim.py compile`: xvhdl only, prints first 5 `ERROR` lines with file/line,
writes a clean log, exits non-zero on error. `sim_xvhdl.log`, `sim_xelab.log` and `sim_xsim.log`
are cleared at the start of every run. Verdict rule: negative evidence (FAIL/MISMATCH/TIMEOUT/
Assertion) always wins over a PASS line in the same log.

## 8. Fixes from user-run console (latest)

Evidence from the user's PowerShell run:
- `xelab FAILED tb_svc_rbf_infer` for quick/full. `hw/logs/sim_xelab.log` shows
  `ERROR: [XSIM 43-3985] ... unrecognised option '-g'` and documents `--generic_top`. **Fixed**:
  `sim.py` now uses `--generic_top NAME=VALUE`.
- `compare.py smoke` reported `vector count mismatch expected=1 sim=0` because `tb_smoke` never
  wrote `build/sim_out.txt`. **Fixed**: tb_smoke now writes one line `smoke <decision> <bit>`.
- Smoke reported `SIM FAIL ... rc=0`: the verdict was driven by a negative line in the testbench
  log, but the exact line was not printed. **Fixed**: sim.py now prints each `EVIDENCE:` line that
  triggered the FAIL so the next console run shows the root cause without opening the log.
  (The smoke `sim_xsim.log` had been cleared by the later quick/full runs, so the original failing
  line is no longer available locally; a re-run is required.)

## 9. Proven root cause (from user's second run) and fix

Smoke evidence: `Failure: FAIL: smoke watchdog expired; state=0 cyc=2169 ep='0' err_cnt=1`.
`err_cnt=1` proves `error_partial` fired and the core returned to IDLE — the LOAD discard path.
Tracing the handshake: in the old RTL, `IDLE` accepted the first feature with `state<=LOAD` but
**did not increment `f_cnt`**. Therefore after 60 TB features `f_cnt=58` at the edge where
`in_last='1'` is sampled, and the condition `in_last='1' and f_cnt /= 59` discarded the vector.
Fix in `controller.vhd`: IDLE now sets `f_cnt <= 1` on the first accepted feature, so the 60th
feature is sampled with `f_cnt=59` and correctly transitions to SCALE.

Quick/full evidence from `hw/logs/sim_xelab.log` line 5: xelab 2018.2 turned
`--generic_top VEC_FILE=...` into two args and then looked for a design unit named
`vectors/tb_input_chunk.txt`. Fix in `sim.py`: pass `--generic_top NAME VALUE` as three
argv elements.

## 10. Second user-run: smoke PASS, quick/full xelab still failing

Evidence: smoke now reports `SIM PASS tb_smoke rc=0` (the f_cnt off-by-one fix worked).
`compare.py smoke` still found 0 vectors because `sim_out.txt` was absent — made robust by
falling back to the `GOT dec=... bit=...` line in `sim_xsim.log` (and using `smoke_expected.txt`
for the expected value).
`sim_xelab.log` showed xelab 2018.2 still treating `--generic_top NAME VALUE` as a generic plus a
design unit. **Fix**: removed all xelab generic overrides; `sim.py` now always writes vectors to
the TB's default `vectors/tb_input.txt` and reads `build/sim_out.txt`. Full-tier chunks are merged
into `build/sim_out_merged.txt` and copied to `build/sim_out.txt` at the end.

## 11. Third user-run: all tiers PASS, but sim_out.txt empty

Evidence: smoke/quick/full all reported `SIM PASS ... [verdict from testbench report]`, and the
main TB printed `PASS: bit-exact against golden vectors` (which requires nvec>0 and errors=0), yet
`sim_out.txt` contained 0 lines. Root cause: the TB clock oscillates forever, so the simulator
never reaches natural end and textio buffers are never flushed — `writeline()` executed but the
file stayed empty. Also `bit_i` was assigned after the write (stale bit). Fixes in both TBs:
`file_close(f_out)` after the last `writeline`, and `bit_i` assigned before writing.

## 12. Real root cause of empty sim_out.txt and false PASS

`hw/logs/sim_xsim.log` (third run) line 24:
`ERROR: Array sizes do not match, left array has 19 elements, right array has 24 elements`
at `hw/rtl/exp_lut.vhd:71`. The interpolation sum added 18-bit `l0_v` directly to a 24-bit
shifted value. This runtime error killed **every** simulation early (during SV_LOOP), so no
`GOT dec=...`, no `writeline`, and no `PASS:` line was ever produced. `sim.py` reported PASS only
because rc=0 and `ERROR` was not in its negative-evidence list.

Fixes: `exp_lut.vhd` now stages the shifted value in `sh_v` and uses
`rv_v := l0_v + resize(sh_v, rv_v'length)`; `sim.py` now treats `ERROR:` as negative evidence and
prints those lines. The earlier `file_close` fixes remain valid and necessary.

## 13. Second width mismatch (coef_mac)

After fixing exp_lut, the smoke run reported `Array sizes do not match, left array has 33
elements, right array has 49 elements`. In `coef_mac.vhd`, `p_v` is 33 bits but the expression
`coef * signed(resize(kq, p_v'length))` multiplied 16-bit × 33-bit = 49 bits. Fixed by using the
natural 17-bit `kq`: `p_v := coef * signed(kq);` (16+17 = 33 bits). All other multiplier widths
were audited: scaler_stage 25×24=49 (declared 49), sq_dist_mac 17×17=34 (declared 34),
svc_rbf_infer gamma 40×32=72 (declared 72).

## 14. Architecture B sweep

After A reaches 0 mismatches, repeat with N_LANES = 1,2,3,4,5,6,10,12,15,20,30,60 (all divide 60;
8 does not and was already shown to rely on zero-padding). Report cycles/vector for each from
`compare.py`.

**Current status: no simulation result, no PASS, no mismatch count.** The final required line
"0 mismatches over N vectors" will be written only after `compare.py` reports it.
