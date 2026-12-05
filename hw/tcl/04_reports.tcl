# 04_reports.tcl -- parse the REAL Vivado reports, write CSV + MD and draw figures
source [file join [file dirname [info script]] vivado_common.tcl]

proc grab {file pattern} {
    if {![file exists $file]} { return "NA" }
    set fp [open $file r]; set txt [read $fp]; close $fp
    if {[regexp $pattern $txt -> v]} { return [string trim $v] }
    return "NA"
}

set u [file join $REP_DIR utilization_impl.txt]
set t [file join $REP_DIR timing_impl.txt]
set p [file join $REP_DIR power.txt]
set d [file join $REP_DIR drc.txt]

set lut   [grab $u {\{\|\s*Slice LUTs\s*\|\s*([0-9,]+)\}}]
set ff    [grab $u {\{\|\s*Slice Registers\s*\|\s*([0-9,]+)\}}]
set bram36[grab $u {\{\|\s*RAMB36/FIFO\s*\|\s*([0-9,]+)\}}]
set bram18[grab $u {\{\|\s*RAMB18\s*\|\s*([0-9,]+)\}}]
set dsp   [grab $u {\{\|\s*DSPs\s*\|\s*([0-9,]+)\}}]
set wns   [grab $t {Worst Negative Slack \(WNS\)\s*:\s*([-0-9.]+)}]
set tns   [grab $t {Total Negative Slack \(TNS\)\s*:\s*([-0-9.]+)}]
set whs   [grab $t {Worst Hold Slack \(WHS\)\s*:\s*([-0-9.]+)}]
set pw    [grab $p {Total On-Chip Power \(W\)\s*:\s*([0-9.]+)}]
set drcv  [grab $d {DRC violations\s*:\s*([0-9,]+)}]

set fmax "NA"
if {$wns ne "NA" && $CLK_NS ne ""} {
    set per [expr {$CLK_NS - $wns}]
    if {$per > 0} { set fmax [format %.2f [expr {1000.0/$per}]] }
}

set csv [file join $REP_DIR hardware_summary.csv]
set first [file exists $csv]
set fp [open $csv a]
if {!$first} {
    puts $fp "RUN,N_LANES,LUT,FF,BRAM36,BRAM18,DSP,WNS_ns,TNS_ns,WHS_ns,Fmax_MHz,Power_W,DRC_violations"
}
puts $fp "L$N_LANES,$N_LANES,$lut,$ff,$bram36,$bram18,$dsp,$wns,$tns,$whs,$fmax,$pw,$drcv"
close $fp

set md [file join $REP_DIR HARDWARE_REPORT.md]
set m [open $md w]
puts $m "# Hardware report (generated from real Vivado reports)"
puts $m ""
puts $m "Research flag, never a diagnosis, not a medical device."
puts $m ""
puts $m "| Metric | Value |"
puts $m "|---|---|"
foreach {k v} [list N_LANES $N_LANES LUT $lut FF $ff BRAM36 $bram36 BRAM18 $bram18 \
                    DSP $dsp WNS_ns $wns TNS_ns $tns WHS_ns $whs Fmax_MHz $fmax \
                    Power_W $pw DRC_violations $drcv] {
    puts $m "| $k | $v |"
}
close $m

# Draw resource/timing/power figures from the CSV (executed INSIDE Vivado TCL).
set py [file join $TCL_DIR make_figures.py]
if {[file exists $py]} {
    if {[catch {exec python $py $csv $FIG_DIR} msg]} {
        puts "WARNING: figure generation failed: $msg"
    } else {
        puts $msg
    }
}
say "reports parsed -> $csv ; figures -> $FIG_DIR"
