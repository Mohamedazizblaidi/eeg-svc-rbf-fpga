# Common paths/variables for the Vivado GUI-TCL flow.
# Source this file or run_all_vivado.tcl from the Vivado TCL console.
# Research flag, never a diagnosis, not a medical device.

set ROOT    [file normalize [file dirname [info script]]/../..]
set HW      [file join $ROOT hw]
set RTL_DIR [file join $HW rtl]
set TB_DIR  [file join $HW tb]
set VEC_DIR [file join $HW vectors]
set TCL_DIR [file join $HW tcl]
set BUILD   [file join $HW build]
set REP_DIR [file join $HW reports]
set FIG_DIR [file join $HW figures]
set PROJ    [file join $BUILD vivado_proj_L${N_LANES}]

# Override these before sourcing run_all_vivado.tcl if needed.
if {![info exists PART]}       { set PART "xc7a35tcpg236-1" }
if {![info exists N_LANES]}    { set N_LANES 8 }
if {![info exists DO_BITSTREAM]} { set DO_BITSTREAM 0 }
if {![info exists CLK_NS]}     { set CLK_NS 10.000 }

file mkdir $BUILD $REP_DIR $FIG_DIR

proc say {msg} { puts "VIVADO-FLOW: $msg" }
