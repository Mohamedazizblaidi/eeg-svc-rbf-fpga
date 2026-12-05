# adhd_svc.sdc -- timing constraints template for adhd_svc_asic
# Research flag, never a diagnosis, not a medical device.
#
# These are CONSTRAINTS, not measured results. The 10 ns period is the
# analytical target from the RTL (100 MHz). Adjust input/output delays to the
# real host system before timing sign-off.

# --- clock -----------------------------------------------------------------
create_clock -name clk -period 10.000 [get_ports clk]
set_clock_uncertainty -setup 0.150 [get_clocks clk]
set_clock_uncertainty -hold  0.100 [get_clocks clk]
set_clock_transition 0.100 [get_clocks clk]

# The core uses a single synchronous active-high reset; no generated clocks.

# --- input delays (relative to clk) ----------------------------------------
# 24-bit raw feature bus and streaming controls from the host.
set_input_delay  -clock clk 2.0 [get_ports in_data]
set_input_delay  -clock clk 2.0 [get_ports in_valid]
set_input_delay  -clock clk 2.0 [get_ports in_last]
set_input_delay  -clock clk 2.0 [get_ports rst]

# --- output delays (relative to clk) ---------------------------------------
set_output_delay -clock clk 2.0 [get_ports out_valid]
set_output_delay -clock clk 2.0 [get_ports out_decision_value]
set_output_delay -clock clk 2.0 [get_ports out_decision]
set_output_delay -clock clk 2.0 [get_ports busy]
set_output_delay -clock clk 2.0 [get_ports error_partial]

# --- don't-touch / exceptions ----------------------------------------------
# No multicycle paths are claimed: the FSM performs one state transition per
# clock, and the analytical cycle budget already includes the full 723-cycle
# inference. Do not add false paths to hide real timing failures.

# If any debug endpoint survives in a particular synthesis run, mark it false:
# set_false_path -to [get_ports dbg_*]

# --- drive/load assumptions ------------------------------------------------
set_driving_cell -lib_cell sky130_fd_sc_hd__inv_1 [get_ports in_data]
set_driving_cell -lib_cell sky130_fd_sc_hd__inv_1 [get_ports in_valid]
set_driving_cell -lib_cell sky130_fd_sc_hd__inv_1 [get_ports in_last]
set_load 0.050 [get_ports out_valid]
set_load 0.050 [get_ports out_decision]
set_load 0.050 [get_ports busy]
set_load 0.050 [get_ports error_partial]
set_load 0.050 [get_ports out_decision_value]
# Exact cell names and loads must be checked against the selected PDK library.
