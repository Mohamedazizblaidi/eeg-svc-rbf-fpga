# Finding: the pre-existing "L1" synthesis netlist is actually 8 lanes

Research flag only. Never a diagnosis, not a medical device.

`hw/build/ghdl/netlist_L1.v` and `hw/build/ghdl/netlist_L8.v` are byte-different files but contain
the same synthesized hardware: both instantiate `svc_controller_Brtl_60_60_8`, i.e. the default
`N_LANES=8`. Synthesis of both files with `yowasp-yosys synth_xilinx -family xc7` produced
identical cell counts, confirming this.

Cause: `hw/verify/open_source/ghdl_flow.py`, function `do_synth`, runs

    ghdl --synth --std=08 --out=verilog svc_rbf_infer

with no `-gN_LANES=...` override, so GHDL elaborates the default generic value (8) for both the
L1 and L8 labels. This also explains the identical L1/L8 rows in
`hw/reports/open_source_resource_estimates.csv`.

Consequence: that CSV is not a valid Architecture A vs B area comparison. No conclusion about the
relative size of A and B may be drawn from it.

Correction applied in Phase 5: `fpga_flow/run_synth_xilinx.py` generates fresh netlists with
explicit `-gN_LANES=1` and `-gN_LANES=8` into `fpga_flow/build/`, verifies the generated module name
contains `_60_60_1` or `_60_60_8`, and synthesizes those. The original files under `hw/build/ghdl/`
are not modified. No VHDL source, constant or vector was changed.

This is a reporting/flow defect, not a hardware correctness defect: GHDL simulations of A and B
used explicit `N_LANES_G` generics and were bit-exact in Phases 0 and 4.
