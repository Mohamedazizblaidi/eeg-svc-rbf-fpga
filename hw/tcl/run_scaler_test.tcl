# run_scaler_test.tcl -- isolate scaler_stage arithmetic
set ROOT [file normalize [file join [file dirname [info script]] ../..]]
set HW [file join $ROOT hw]
set PROJ [file join $HW build vivado_scaler]
proc say {m} { puts "SCALER-FLOW: $m" }
catch { close_sim }; catch { close_project }
create_project -force adhd_scaler $PROJ -part xc7a35tcpg236-1
set_property target_language VHDL [current_project]
set_property ENABLE_VHDL_2008 1 [current_project]
add_files "{[file join $HW rtl scaler_stage.vhd]}"
add_files "{[file join $HW tb tb_scaler_unit.vhd]}"
set_property top tb_scaler_unit [get_filesets sim_1]
update_compile_order -fileset sources_1
update_compile_order -fileset sim_1
say "launching scaler unit simulation"
launch_simulation -simset sim_1 -mode behavioral
run 200 ns
say "scaler unit done"
