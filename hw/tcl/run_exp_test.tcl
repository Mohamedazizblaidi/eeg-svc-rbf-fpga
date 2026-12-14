# run_exp_test.tcl -- isolate exp_lut at t=0
set ROOT [file normalize [file join [file dirname [info script]] ../..]]
set HW [file join $ROOT hw]
set PROJ [file join $HW build vivado_explut]
proc say {m} { puts "EXP-FLOW: $m" }
catch { close_sim }; catch { close_project }
create_project -force adhd_explut $PROJ -part xc7a35tcpg236-1
set_property target_language VHDL [current_project]
set_property ENABLE_VHDL_2008 1 [current_project]
add_files "{[file join $HW rtl weights_pkg.vhd]}"
add_files "{[file join $HW rtl exp_lut.vhd]}"
add_files "{[file join $HW tb tb_exp_lut_unit.vhd]}"
set_property top tb_exp_lut_unit [get_filesets sim_1]
update_compile_order -fileset sources_1
update_compile_order -fileset sim_1
say "launching exp_lut unit simulation"
launch_simulation -simset sim_1 -mode behavioral
run 200 ns
say "exp_lut unit done"
