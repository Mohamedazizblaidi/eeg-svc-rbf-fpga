# Master flow -- source this from the VIVADO TCL CONSOLE (no PC terminal).
#   cd "C:/Users/ACER/Downloads/EEG ADHD"
#   source hw/tcl/run_all_vivado.tcl
# Optional overrides BEFORE sourcing:
#   set N_LANES 1       ;# Architecture A
#   set DO_SIM 0        ;# skip simulation
#   set DO_BITSTREAM 1  ;# write .bit
# Research flag, never a diagnosis, not a medical device.

source [file join [file dirname [info script]] vivado_common.tcl]
if {![info exists DO_SIM]} { set DO_SIM 1 }
say "===== FULL VIVADO FLOW : N_LANES=$N_LANES ====="

source [file join $TCL_DIR 00_setup.tcl]
if {$DO_SIM} { source [file join $TCL_DIR 01_simulate.tcl] }
source [file join $TCL_DIR 02_synthesize.tcl]
source [file join $TCL_DIR 03_implement.tcl]
source [file join $TCL_DIR 04_reports.tcl]
say "===== FLOW COMPLETE : N_LANES=$N_LANES ====="
