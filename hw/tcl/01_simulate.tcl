# 01_simulate.tcl -- behavioral simulation, bit-exact check against golden vectors
source [file join [file dirname [info script]] vivado_common.tcl]
say "behavioral simulation (N_LANES=$N_LANES)"

# number of vectors in the numeric input file
set fin [open [file join $VEC_DIR tb_input.txt] r]
set nvec 0
while {[gets $fin line] >= 0} {
    if {[string trim $line] eq "" || [string range [string trim $line] 0 0] eq "#"} { continue }
    incr nvec
}
close $fin
if {$nvec == 0} { error "tb_input.txt is empty" }

set_property top tb_svc_rbf_infer [get_filesets sim_1]
set_property generic [list \
    "N_LANES_G=$N_LANES" \
    "N_VECTORS_G=$nvec" \
    "VEC_FILE=[file join $VEC_DIR tb_input.txt]" \
    "OUT_FILE=[file join $BUILD sim_out.txt]" \
    "STATUS_FILE=[file join $BUILD sim_status.txt]"] [get_filesets sim_1]

launch_simulation -simset sim_1 -mode behavioral
run all

set stf [file join $BUILD sim_status.txt]
if {![file exists $stf]} { error "simulation produced no status file: $stf" }
set fp [open $stf r]; set status [string trim [read $fp]]; close $fp
puts "SIMULATION STATUS: $status"
if {![string match PASS* $status]} { error "SIMULATION FAILED: $status" }
say "bit-exact simulation PASS over $nvec vectors"
