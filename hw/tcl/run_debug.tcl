# run_debug.tcl -- FAST datapath probe (single vector, ~800 cycles)
# Run from the repository root in the Vivado TCL console:
#   source hw/tcl/run_debug.tcl
# Research flag, never a diagnosis, not a medical device.

set ROOT   [file normalize [file join [file dirname [info script]] ../..]]
set HW     [file join $ROOT hw]
set RTLD   [file join $HW rtl]
set TBD    [file join $HW tb]
set VEC    [file join $HW vectors tb_input.txt]
set PROJ   [file join $HW build vivado_dbg]
set PART   "xc7a35tcpg236-1"

proc say {m} { puts "DBG-FLOW: $m" }

catch { close_sim }
catch { close_project }
say "creating probe project at $PROJ"
create_project -force adhd_dbg $PROJ -part $PART
set_property target_language VHDL [current_project]
set_property ENABLE_VHDL_2008   1  [current_project]

foreach f [glob [file join $RTLD *.vhd]] { add_files "{$f}" }
add_files "{[file join $TBD tb_debug_datapath.vhd]}"

set_property top tb_debug_datapath [get_filesets sim_1]
set_property generic [list \
  "N_LANES_G=8" \
  "VEC_FILE=$VEC" \
] [get_filesets sim_1]

update_compile_order -fileset sources_1
update_compile_order -fileset sim_1
say "launching behavioral simulation"
launch_simulation -simset sim_1 -mode behavioral
say "running 100 us"
run 100 us
say "probe done"
