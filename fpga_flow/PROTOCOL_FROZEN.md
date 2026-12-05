# Phase 5 frozen FPGA implementation protocol

Research flag only. Never a diagnosis, not a medical device.

1. Source of truth for hardware is the existing GHDL-generated Verilog netlists
   `hw/build/ghdl/netlist_L1.v` (Architecture A) and `netlist_L8.v` (Architecture B). The deployed
   RTL, constants and vectors are not modified.
2. Only open-source tools are used: GHDL for elaboration of the Verilog netlists already produced,
   `yowasp-yosys` for `synth_xilinx` mapping to Xilinx 7-series primitives. No Vivado tool,
   Vivado log, Vivado report or Vivado-derived number is used or cited.
3. Synthesis results are **estimates**, not sign-off. They are reported with the exact command,
   tool version, target part, and the caveat that no timing, power, or place-and-route sign-off is
   implied.
4. Architecture A and B are synthesized separately from their own netlists. Earlier generic rows
   that listed L1 and L8 as identical are not reused as an A-vs-B comparison.
5. Place-and-route is attempted only if `nextpnr-xilinx` (or an equivalent open-source tool) and a
   matching Xilinx 7-series chip database are actually available. If unavailable, the absence is
   reported explicitly; no Fmax or utilization figure is inferred from synthesis alone.
6. Bitstream generation and board programming are reported as not performed unless a complete,
   verified open-source flow is present. No claims of deployability are made from simulation.
7. A GTKWave waveform, if produced, is generated from a small vector set with GHDL `--vcd` and is
   labelled as a simulation artifact, not hardware evidence.
8. Every reported number is written to a machine-readable CSV/JSON with its source command and
   timestamp. Failed or incomplete runs are recorded as such and never used as results.
9. This protocol is frozen before synthesis results are accepted; no target or metric is chosen
   from the synthesis output.
