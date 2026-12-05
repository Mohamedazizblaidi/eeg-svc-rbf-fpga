# Architecture A (resource-minimal, N_LANES=1) -- source from Vivado TCL console.
set N_LANES 1
set DO_BITSTREAM 0
source [file join [file dirname [info script]] run_all_vivado.tcl]
