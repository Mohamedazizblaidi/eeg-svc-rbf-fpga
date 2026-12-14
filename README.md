# EEG SVC-RBF FPGA Research Project

**Research only. Not a diagnosis, clinical screening tool, or medical device.**

This repository contains a fixed-point support-vector classifier with a radial-basis-function
kernel (SVC-RBF), its VHDL inference implementation, and research reports for subject-level EEG
classification. The hardware accepts **60 precomputed features for one subject**. It does not
process raw EEG, extract features, or train the model.

## Release and reproducibility status

The repository includes the trained model constants and a small set of synthetic test vectors.
These support running the software reference/emulator and checking the RTL structure. The bundled
synthetic cases matched the integer golden model in the cleanup validation. A real GHDL simulation
was **not** run during that validation; use the commands below to run it with GHDL installed.

The complete machine-learning workflow is not a data-free clean-clone reproduction. It requires
the source dataset, creates participant-level files locally, and depends on the Python packages
listed in [`ml_project/requirements.txt`](ml_project/requirements.txt). Those generated files are
intentionally excluded from this release. Historical reports describe experiments run before
participant-level artifacts were removed; they should not be read as results newly reproduced
from the bundled synthetic cases.

### Privacy, dataset terms, and Git history

- The source EEG dataset is separately attributed below and distributed under its own CC BY 4.0
  terms; the repository's MIT code license does not apply to it. A dataset license does not establish
  participant consent, ethics approval, or permission for every downstream use.
- Learned parameters, including transformed support-vector values, are retained so the hardware
  model remains runnable. They are data-derived; this project makes no differential-privacy or
  membership-inference guarantee, and their redistribution and consent status have not been
  independently established.
- Participant-level tables, split lists, predictions, and vectors have been removed from the
  current working tree. Locally regenerating them does not make them safe to publish; do not commit
  them.
- **Working-tree cleanup does not erase older commits.** Artifacts committed in previously
  published Git history remain obtainable until that history is rewritten and the rewritten
  history is published. This cleanup has not rewritten history or pushed any changes; forks and
  caches may also retain old copies.

Review these risks and applicable dataset terms before redistributing the dataset, model, or
repository.

## Repository contents

| Path | Purpose |
|---|---|
| `Dataset/` | Source EEG dataset (Git LFS) |
| `dataset_assessment/` | Dataset profiling, quality and leakage-risk reports |
| `ml_project/` | Feature generation, model workflow, aggregate reports and figures |
| `software_outputs/` | Integer golden model and exported constants |
| `hw/rtl/` | Synthesizable VHDL-2008 inference core |
| `hw/tb/` | VHDL testbenches |
| `hw/vectors/` | Model memories, formats, and synthetic public edge cases |
| `hw/verify/` | RTL audit, emulator, predictions and test-vector export |
| `experiments/` | Float/fixed comparison, calibration, abstention and pruning studies |
| `fpga_flow/` | Open-source synthesis estimates and waveform utilities |
| `tb_extra/` | Additional synthetic verification-set generator and regression tests |
| `Explanation/` | Plain-language project explanations |

## Quick start: bundled model and synthetic checks

### 1. Clone the repository and fetch Git LFS data

Install Git LFS before cloning if you also need the source dataset:

```bash
git lfs install
git clone https://github.com/Mohamedazizblaidi/eeg-svc-rbf-fpga.git
cd eeg-svc-rbf-fpga
git lfs pull
```

The model files and synthetic checks do not require regenerating participant-level derivatives.
The dataset is only needed for the ML workflow described below.

### 2. Install Python dependencies

The pinned environment is Python 3.13 with packages in `ml_project/requirements.txt`:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r ml_project/requirements.txt
```

On Windows, activate with `.venv\Scripts\activate` instead. The requirements include the
machine-learning and plotting stack; installation may be more than is needed for the RTL-only
checks.

### 3. Run bundled checks

From the repository root:

```bash
python hw/verify/rtl_audit.py
python hw/verify/rtl_emulator.py
python hw/verify/edge_cases.py
python hw/verify/predict.py
```

The audit and emulator run without an HDL simulator. `edge_cases.py` and `predict.py` use the
bundled model and synthetic edge cases. They write generated outputs under ignored paths.

### 4. Run real VHDL simulation (requires GHDL)

Install a GHDL build with VHDL-2008 support and ensure `ghdl` is on `PATH`. Then run:

```bash
python hw/verify/open_source/ghdl_flow.py --step sim --lanes 8
python hw/verify/open_source/ghdl_flow.py --step sim --lanes 1
```

The flow uses the bundled synthetic vectors. It creates simulator inputs and build products in
ignored output directories. Alternatively set `GHDL_PATH` to the executable location. For an
optional open-source synthesis estimate, install YoWASP Yosys (`python -m pip install
yowasp-yosys`) and run:

```bash
python hw/verify/open_source/ghdl_flow.py --step all --lanes 8
```

The synthesis estimate is not a Vivado result, place-and-route result, timing sign-off, or
measurement on physical hardware.

## Recreate local ML inputs

Only proceed if you have the right to use the source data for this purpose. The following commands
create participant-level derivatives locally:

```bash
python ml_project/src/data/build_subject_table.py
python ml_project/src/data/split.py
python hw/verify/export_test_vectors.py
```

The scripts create subject features and split files under `ml_project/data/`, and participant
vectors under `hw/vectors/`. These are ignored by Git because they contain participant-level or
data-derived information. Do not remove the ignore rules or commit these outputs. The feature
exporter requires the locally generated features and the bundled selected-feature metadata.

The study scripts are in `experiments/float_vs_fixed/`, `experiments/pruning/`, and
`experiments/calibration/`. Reports summarize the prior study; rerunning the full analyses requires
the local data products and may take substantial time.

## Model and hardware

The model uses 60 selected features and 60 support vectors. Preprocessing and feature selection are
part of the software pipeline; the hardware performs fixed-point inference only. The RTL supports
one-lane and eight-lane configurations. Their cycle counts are design-model estimates at the
stated 100 MHz target, not measured FPGA performance.

| Quantity | Representation |
|---|---|
| Raw input | signed 24-bit, 14 fractional bits |
| Scaled feature / support vector | signed 16-bit, 11 fractional bits |
| Dual coefficient | signed 16-bit, 8 fractional bits |
| Squared distance | signed 40-bit, 22 fractional bits |
| Kernel lookup table | 2,049 unsigned 17-bit entries |
| Accumulator | signed 48-bit, 24 fractional bits |

The inference implementation and integer golden model are in `hw/rtl/` and
`software_outputs/golden_reference.py`.

## Reported study results and limitations

The aggregate held-out results in `ml_project/reports/final_report.md` were reported for a test set
of 19 subjects: accuracy 0.737 and ROC-AUC 0.733 (95% bootstrap interval 0.478–0.936). The
interval includes 0.5; the sample is small, and no external cohort was used. These are reported
study results, not a claim that the ML pipeline was rerun from this public checkout.

Open-source resource estimates and verification documentation are in
[`HARDWARE_VERIFICATION.md`](HARDWARE_VERIFICATION.md) and `hw/reports/`. No vendor synthesis,
place-and-route, bitstream, power measurement, timing sign-off, or physical FPGA validation is
provided. Historical verification included participant-derived vectors that are no longer
distributed; the current public test inputs are synthetic.

No clinical validity or safety is established. Do not use the project to make decisions about a
person.

## Licenses and citation

Project code is licensed under the [MIT License](LICENSE), except for material with separate terms.
The source dataset has separate CC BY 4.0 terms and requires its own attribution; check the dataset
source and applicable terms before redistribution. The status of retained data-derived model
artifacts should also be reviewed independently.

Dataset citation:

> A. Motie Nasrabadi, A. Allahverdy, M. Samavati and M. R. Mohammadi, “EEG data for ADHD / Control
> children,” IEEE DataPort, 2020, DOI [10.21227/rzfh-zn36](https://doi.org/10.21227/rzfh-zn36).

**Research only. Not a diagnosis, clinical screening tool, or medical device.**
