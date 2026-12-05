# read_log.tcl -- source from the VIVADO TCL CONSOLE after a flow run.
# Finds Vivado logs in the workspace, prints ERROR / CRITICAL WARNING lines
# with context and writes a summary to hw/reports/vivado_log_issues.txt.
# Research flag, never a diagnosis, not a medical device.

source [file join [file dirname [info script]] vivado_common.tcl]

set candidates [list \
    [file join $ROOT vivado.log] \
    [file join $ROOT vivado.jou] \
    [file join $BUILD vivado_proj_L8 vivado.log] \
    [file join $BUILD vivado_proj_L8 vivado.jou] \
    [file join $BUILD vivado_proj_L1 vivado.log] \
    [file join $BUILD vivado_proj_L1 vivado.jou] \
    [file join $BUILD vivado.log] \
    [file join $REP_DIR synthesis.log] \
    [file join $REP_DIR implementation.log] \
]

set found {}
foreach f $candidates { if {[file exists $f]} { lappend found $f } }
if {[llength $found] == 0} {
    puts "NO VIVADO LOG FOUND YET."
    puts "Vivado writes 'vivado.log' into the directory from which the GUI was launched,"
    puts "and sometimes into the project directory. Run the flow first:"
    puts "  cd \"C:/Users/ACER/Downloads/EEG ADHD\""
    puts "  source hw/tcl/run_archB.tcl"
    puts "Then source this file again."
    return
}

set out [open [file join $REP_DIR vivado_log_issues.txt] w]
set total 0
foreach f $found {
    puts "\n=== LOG: $f ==="
    puts $out "=== LOG: $f ==="
    set fp [open $f r]
    set lines [split [read $fp] "\n"]
    close $fp
    for {set i 0} {$i < [llength $lines]} {incr i} {
        set ln [lindex $lines $i]
        if {[regexp -nocase {ERROR|CRITICAL WARNING|FAILED|FATAL} $ln]} {
            incr total
            set lo [expr {$i>1 ? $i-2 : 0}]
            set hi [expr {$i+2 < [llength $lines] ? $i+2 : [llength $lines]-1}]
            set ctx ""
            for {set j $lo} {$j <= $hi} {incr j} { append ctx "[lindex $lines $j]\n" }
            puts "line [expr {$i+1}]: $ln"
            puts $out "line [expr {$i+1}]: $ln"
        }
    }
}
close $out
puts "\nTotal ERROR/CRITICAL lines: $total"
puts "Full issue list: [file join $REP_DIR vivado_log_issues.txt]"
