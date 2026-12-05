# 00_setup.tcl -- create/refresh the Vivado project (GUI session, TCL console)
source [file join [file dirname [info script]] vivado_common.tcl]
say "creating project at $PROJ"

# Release a running simulation/project in THIS session before recreating.
catch {close_sim}
catch {close_project}
create_project -force adhd_svc $PROJ -part $PART
set_property target_language VHDL [current_project]

# VHDL-2008 RTL + testbenches
set rtl_files [glob -nocomplain [file join $RTL_DIR *.vhd]]
set tb_files  [glob -nocomplain [file join $TB_DIR  *.vhd]]
# Vivado 2018.2 splits unquoted paths at spaces; brace-quote EACH file.
foreach f $rtl_files { add_files "{$f}" }
foreach f $tb_files  { add_files "{$f}" }
# Vivado 2018.2 has no writable per-file vhdl_version property; VHDL-2008 is
# enabled at PROJECT level (verified with list_property / set_property).
set_property ENABLE_VHDL_2008 1 [current_project]

# XDC: core-only (no pin constraints) for clean core numbers
add_files "{[file join $TCL_DIR core_ooc.xdc]}"

set_property top svc_rbf_infer [get_filesets sources_1]
update_compile_order -fileset sources_1
update_compile_order -fileset sim_1
say "setup complete: [llength $rtl_files] RTL files, [llength $tb_files] TB files"
