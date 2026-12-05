# 03_implement.tcl -- place & route, timing/power/DRC reports, optional bitstream
source [file join [file dirname [info script]] vivado_common.tcl]
say "implementation"

if {[get_designs -quiet] eq ""} {
    open_checkpoint [file join $BUILD synth_${N_LANES}.dcp]
}
opt_design
place_design
route_design

report_utilization -file [file join $REP_DIR utilization_impl.txt]
report_timing_summary -file [file join $REP_DIR timing_impl.txt] -delay_type max -report_unconstrained
report_power -file [file join $REP_DIR power.txt]
report_drc -file [file join $REP_DIR drc.txt]
report_methodology -file [file join $REP_DIR methodology.txt]

write_checkpoint -force [file join $BUILD impl_${N_LANES}.dcp]
if {$DO_BITSTREAM} {
    write_bitstream -force [file join $BUILD adhd_svc_L${N_LANES}.bit]
    say "bitstream written"
}
say "implementation complete"
