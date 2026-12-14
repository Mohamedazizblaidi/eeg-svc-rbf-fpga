# 14. Full Project Flow as Mermaid Diagrams

These diagrams show every major step of the project, from the raw EEG file to the final
honest verification statement. If your Markdown viewer supports Mermaid, they render directly.
Plain-text descriptions are included underneath each one.

This is a historical project-flow diagram. Participant-level vectors and per-person outputs
shown in the original workflow are not included in the public release.

---

## Diagram 1 — The entire project, phase by phase

```mermaid
flowchart TD
    subgraph P0["PHASE 0 - Goal and safety rule"]
        G1["Goal: research classification flag<br/>ADHD vs Control from EEG"]
        G2["Hard rule: research flag only<br/>never a diagnosis<br/>not a medical device"]
        G1 --> G2
    end

    subgraph P1["PHASE 1 - Dataset and validity"]
        D1["Dataset/adhdata.csv<br/>2,166,383 rows, 21 columns<br/>121 subjects: 61 ADHD / 60 Control<br/>ages 7-12, 19 channels, 128 Hz"]
        D2["Data quality check<br/>0 missing values, 45 duplicate rows<br/>coarse quantization, unknown units"]
        D3{"Readiness decision"}
        D4["Subject-level aggregation<br/>one row per subject"]
        D5["Leakage controls<br/>exclude ID and row order<br/>grouped CV by subject"]
        D6["Feature engineering<br/>380 subject-level features"]
        D7["Feature selection<br/>best 60 features<br/>inside the CV pipeline"]
        D1 --> D2 --> D3
        D3 -->|"conditionally ready<br/>research only"| D4
        D4 --> D5 --> D6 --> D7
    end

    subgraph P2["PHASE 2 - Machine learning"]
        M1["Benchmark<br/>19 models x 3 feature sets<br/>5-fold grouped CV"]
        M2["Baselines<br/>dummy 0.548, LogReg 0.77-0.83"]
        M3["Hyperparameter search<br/>SVC-RBF C=31.43, gamma=0.004335"]
        M4["Nested grouped CV<br/>BAcc 0.762, AUC 0.860"]
        M5["Repeated 5x5 grouped CV<br/>BAcc 0.778 +/- 0.031<br/>AUC 0.843 +/- 0.013"]
        M6["Frozen 19-subject test set<br/>BAcc 0.739, CI 0.518 to 0.917<br/>AUC 0.733, CI 0.478 to 0.936"]
        M7["Decision rule<br/>bit = 1 if value greater than threshold<br/>SVC agreement 1.0"]
        M8["Explainability<br/>permutation importance + SHAP"]
        M1 --> M2 --> M3 --> M4 --> M5 --> M6 --> M7
        M6 --> M8
    end

    subgraph P3["PHASE 3 - Export and deployment"]
        E1["Fixed-point design<br/>formats.json"]
        E2["Integer golden model<br/>golden_reference.py"]
        E3["Export constants<br/>mean, inv_scale, sv, dual,<br/>exp_lut .mem files"]
        E4["Generate weights_pkg.vhd<br/>2049-entry LUT + 60 SVs"]
        E5["Participant-derived local vectors<br/>not distributed"]
        E1 --> E2 --> E3 --> E4 --> E5
    end

    subgraph P4["PHASE 4 - VHDL hardware design"]
        H1["Synthesizable VHDL-2008<br/>no vendor IP"]
        H2["Modules: controller, scaler_stage,<br/>sq_dist_mac, exp_lut,<br/>coef_mac, svc_rbf_infer, top_uart"]
        H3["Architecture A<br/>N_LANES=1, 3843 cycles<br/>38.43 us at 100 MHz target"]
        H4["Architecture B<br/>N_LANES=8, 723 cycles<br/>7.23 us at 100 MHz target"]
        H5["TCL flow<br/>setup, simulate, synthesize,<br/>implement, reports"]
        H1 --> H2
        H2 --> H3
        H2 --> H4
        H3 --> H5
        H4 --> H5
    end

    subgraph P5["PHASE 5 - Simulation and bug fixes"]
        V1["Unit tests<br/>scaler exact, exp_lut checkpoints"]
        V2["BUG 1 found<br/>t=0 kernel was 0, should be 65536"]
        V3["Fix 1<br/>frac=0 bypass + greater-or-equal boundary"]
        V4["Vector 0 proven in real simulator<br/>K34=65536, acc=47549148<br/>got 16813527 / 1 MATCH"]
        V5["Historical full-vector run<br/>exposed an accumulator bug<br/>individual values omitted"]
        V6["BUG 2 found<br/>accumulator never cleared<br/>carried 703 previous sums"]
        V7["Fix 2<br/>add clr to coef_mac<br/>clear at start of each vector"]
        V1 --> V2 --> V3 --> V4 --> V5 --> V6 --> V7
    end

    subgraph P6["PHASE 6 - Interruption"]
        X1["Vivado removed<br/>SSD degraded after install"]
        X2["Full post-fix HDL run<br/>NOT completed"]
        X3["Synthesis and implementation<br/>NOT completed<br/>NO hardware figures exist"]
        X1 --> X2 --> X3
    end

    subgraph P7["PHASE 7 - Completion without Vivado"]
        Z1["Software RTL emulator<br/>mirrors VHDL operation by operation"]
        Z2["8 bundled synthetic edge cases<br/>0 mismatches, PASS"]
        Z3["Static port audit<br/>7 entities, 6 instantiations, PASS"]
        Z4["Local hardware-model predictions<br/>synthetic inputs by default<br/>output ignored by Git"]
        Z5["Documentation<br/>HARDWARE_VERIFICATION.md<br/>EXPLAIN_TOMORROW folder"]
        Z6["Final honest claim<br/>arithmetic verified, hardware unmeasured<br/>research flag only"]
        Z1 --> Z2
        Z1 --> Z3
        Z1 --> Z4
        Z2 --> Z5
        Z3 --> Z5
        Z4 --> Z5
        Z5 --> Z6
    end

    G2 --> D1
    D7 --> M1
    M6 --> E1
    M7 --> E1
    E4 --> H1
    E5 --> V1
    H5 --> V1
    V7 --> X1
    V4 --> Z1
    V7 --> Z1
    X3 --> Z1
```

**Plain-text version of Diagram 1:**

0. Set the goal and the safety rule (research flag, never a diagnosis).
1. Load the EEG dataset, check its quality, decide it is conditionally ready, aggregate to one row
   per subject, apply leakage controls, engineer 380 features, select the best 60.
2. Benchmark models, tune the SVC-RBF, run grouped cross-validation, evaluate on the frozen
   19-subject test set, record the decision rule and explainability results.
3. Design the fixed-point formats, write the integer golden model, export the constants, generate
   `weights_pkg.vhd`, and generate the 2,146 test vectors.
4. Write the VHDL modules, build two architectures (A small, B fast), and prepare the TCL flow.
5. Run unit tests and debug probes; find and fix bug 1 (the zero kernel) and bug 2 (the uncleared
   accumulator); prove vector 0 bit-exact in the real simulator.
6. Vivado is removed after the SSD degrades; the full post-fix HDL run and synthesis never
   complete, so no hardware figures exist.
7. Finish with a software RTL emulator (8 synthetic cases PASS), a static port audit (PASS), and
   aggregate documentation. Historical participant-level outputs are not distributed.

---

## Diagram 2 — What happens inside one inference

```mermaid
sequenceDiagram
    participant Host as Testbench or host
    participant Ctrl as Controller
    participant Scale as Scaler stage
    participant Dist as Distance lanes
    participant Exp as exp_lut
    participant Mac as coef_mac
    participant Out as Output logic

    Host->>Ctrl: in_valid plus 60 raw features
    Ctrl->>Scale: scale_en, one feature per clock
    Scale-->>Ctrl: scaled 16-bit features
    loop 60 support vectors
        Ctrl->>Dist: clear then enable, G groups
        Dist-->>Ctrl: squared distance s2, 40-bit
        Ctrl->>Exp: exp_en and t = gamma times s2 shift
        Exp-->>Ctrl: kq = exp minus t in Q0.16
        Ctrl->>Mac: coef_en plus dual_i plus kq
        Mac-->>Ctrl: accumulator += dual_i times kq
    end
    Ctrl->>Out: finish_en: value = saturate acc plus intercept
    Out-->>Host: out_valid plus decision value and bit
```

**Plain-text version of Diagram 2:**

The host sends 60 raw features. The controller asks the scaler to clean them one per clock tick.
Then, for each of the 60 support vectors: the distance lanes accumulate squared differences, the
exponential table converts the distance into a similarity, and the coefficient unit adds the
weighted similarity to a running total. Finally the intercept is added, the result is clamped,
and the decision value plus bit are returned.

---

## Diagram 3 — The verification and bug-fixing loop

```mermaid
flowchart LR
    A["Write RTL"] --> B["Compare with golden<br/>number by number"]
    B --> C{"Exact match?"}
    C -->|"no"| D["Add debug taps<br/>isolate the stage"]
    D --> E["Find first<br/>diverging value"]
    E --> F["Fix the RTL"]
    F --> B
    C -->|"yes"| G["Record PASS"]
    G --> H["Next vector or next unit test"]
```

**Plain-text version of Diagram 3:**

Write the RTL, compare it with the golden model number by number, and if anything differs, add
debug outputs, find the first value that diverges, fix the RTL, and compare again. This loop is
exactly how both bugs were found. It only stops when the values match, then moves to the next
vector or unit test.

---

## How to use these diagrams tomorrow

- Diagram 1 is your **overview slide**. Point at each phase as you describe it.
- Diagram 2 is your **"how the chip works" slide**.
- Diagram 3 is your **"why we trust it" slide** — it explains the method, not just the result.

Remember the two sentences that matter most:
> "This is a research flag, not a diagnosis."
> "We have no measured hardware numbers, so I will not quote any."

Research flag only — never a diagnosis, not a medical device.
