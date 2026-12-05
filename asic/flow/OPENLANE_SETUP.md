# From RTL to GDSII with OpenLane 2 + SKY130

**Research flag, never a diagnosis, not a medical device.**

This guide is for the physical-design stage that produces a real layout.
Nothing in this file has been executed in the current Windows environment:
Docker is not installed and the SKY130 PDK is not present. Follow it in WSL2
(or native Linux).

## 1. Why WSL2

OpenLane 2, OpenROAD, KLayout, and the SKY130 PDK are Linux-first tools. On
this Windows PC, install WSL2 with Ubuntu:

```powershell
wsl --install -d Ubuntu-22.04
```

Then, inside Ubuntu:

```bash
sudo apt update
sudo apt install -y git python3-pip python3-venv build-essential
```

## 2. Install OpenLane 2 and the PDK

Use a virtual environment to keep the system clean:

```bash
python3 -m venv ~/.openlane-venv
source ~/.openlane-venv/bin/activate
pip install --upgrade pip
pip install openlane volare
```

List available SKY130 PDK versions, then enable one:

```bash
volare ls --pdk sky130
volare enable --pdk sky130 <version-from-the-list>
export PDK_ROOT="$HOME/.volare"
export PDK=sky130A
```

Confirm the tools:

```bash
openlane --version
yosys -V
```

OpenLane 2 config keys can change between releases. The shipped
`openlane2_config.json` uses only the stable core keys
(`DESIGN_NAME`, `VERILOG_FILES`, `CLOCK_PORT`, `CLOCK_PERIOD`,
`DESIGN_IS_CORE`). Add floorplan/power keys such as `DIE_AREA`, `CORE_AREA`,
`FP_CORE_UTIL`, `PL_TARGET_DENSITY`, or `VDD_PIN`/`GND_PIN` only after
checking `openlane --help` and the config generated for your version.

## 3. Produce the ASIC top Verilog netlist

The ASIC top is VHDL (`asic/rtl/adhd_svc_asic.vhd`). GHDL must analyse the
core first, then synthesise the wrapper to Verilog. From the project root
mounted in WSL (e.g. `/mnt/c/Users/ACER/Downloads/EEG ADHD`):

```bash
cd "asic"
ghdl -a --std=08 ../hw/rtl/weights_pkg.vhd
ghdl -a --std=08 ../hw/rtl/scaler_stage.vhd
ghdl -a --std=08 ../hw/rtl/sq_dist_mac.vhd
ghdl -a --std=08 ../hw/rtl/exp_lut.vhd
ghdl -a --std=08 ../hw/rtl/coef_mac.vhd
ghdl -a --std=08 ../hw/rtl/controller.vhd
ghdl -a --std=08 ../hw/rtl/svc_rbf_infer.vhd
ghdl -a --std=08 rtl/adhd_svc_asic.vhd
ghdl --synth --std=08 -e adhd_svc_asic > build/adhd_svc_asic_netlist.v
```

Exact GHDL `--synth` flags vary by release; check `ghdl --help`. The existing
`hw/verify/open_source/ghdl_flow.py` already contains a working GHDL synthesis
invocation you can copy (it produced `hw/build/ghdl/netlist_L8.v`).

## 4. Run the flow

From the project root:

```bash
source ~/.openlane-venv/bin/activate
export PDK_ROOT="$HOME/.volare"
export PDK=sky130A
openlane asic/flow/openlane2_config.json
```

OpenLane 2 runs synthesis, floorplanning, placement, CTS, routing, extraction,
STA, and GDSII stream-out. Results land in a timestamped directory such as
`runs/adhd_svc_asic_<date>/results/final/gds/adhd_svc_asic.gds`.

## 5. What to check before claiming anything

1. **Timing**: `WNS >= 0` and `TNS = 0` at the 10 ns constraint in the OpenSTA
   report. The 7.23 µs inference latency is only valid if this passes.
2. **Equivalence**: gate-level simulation of all 2,146 vectors with the SKY130
   cell models gives 0 mismatches.
3. **DRC/LVS/antenna**: zero violations in the final reports.
4. **Power/IR/EM**: no violations; report only measured numbers.
5. **Area**: quote the post-P&R core area, not the generic Yosys cell count.

Until these five checks pass, the honest statement is:

> "The RTL is bit-exact on 2,146 vectors and synthesisable with open-source
> tools. Full SKY130 place-and-route and sign-off have not been completed, so
> area, timing, and power figures are not yet available."

## 6. Tape-out

A public MPW shuttle (for example the Efabless/Google SKY130 programme) accepts
GDSII plus the required documentation and release checks. Book a shuttle slot,
follow its submission checklist, and plan a bring-up board with a clock source,
reset, the 24-bit input bus, and a way to capture the 48-bit decision value.

**Research flag only — never a diagnosis, not a medical device.**
