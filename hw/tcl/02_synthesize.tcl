# 02_synthesize.tcl -- RTL synthesis and pre-implementation reports
source [file join [file dirname [info script]] vivado_common.tcl]
say "synthesis (N_LANES=$N_LANES)"

if {[get_property TOP [current_fileset]] ne "svc_rbf_infer"} {
    set_property top svc_rbf_infer [get_filesets sources_1]
}

synth_design -top svc_rbf_infer -part $PART -generic [list "N_LANES=$N_LANES"]

report_utilization -file [file join $REP_DIR utilization_synth.txt]
report_timing_summary -file [file join $REP_DIR timing_synth.txt] -delay_type max -report_unconstrained
write_checkpoint -force [file join $BUILD synth_${N_LANES}.dcp]
say "synthesis complete: [file join $BUILD synth_${N_LANES}.dcp]"
