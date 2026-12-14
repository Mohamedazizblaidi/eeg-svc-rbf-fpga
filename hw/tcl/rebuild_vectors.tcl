# rebuild_vectors.tcl -- regenerate numeric tb_input.txt from synthetic edge cases
# edge_cases.txt = "# header", then: <name> <decision_q> <bit> <60 raw inputs>
# tb_input.txt   = <decision_q> <bit> <60 raw inputs>   (name + header stripped)
# 01_simulate.tcl auto-counts lines into N_VECTORS_G, so no other edit needed.
set ROOT [file normalize [file join [file dirname [info script]] ../..]]
set HW  [file join $ROOT hw]
set SRC [file join $HW vectors edge_cases.txt]
set DST [file join $HW vectors tb_input.txt]

set fin  [open $SRC r]
set fout [open $DST w]
set n 0
while {[gets $fin line] >= 0} {
    set t [string trim $line]
    if {$t eq "" || [string range $t 0 0] eq "#"} { continue }
    set f [regexp -all -inline {\S+} $t]
    if {[llength $f] < 62} {
        close $fin; close $fout
        error "malformed line [expr {$n+2}]: expected >= 62 fields, got [llength $f]"
    }
    puts $fout [join [lrange $f 1 end] " "]
    incr n
}
close $fin
close $fout
puts "REBUILD-VECTORS: wrote $n vectors to $DST"
