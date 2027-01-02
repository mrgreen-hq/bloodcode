# Run from any directory with a graphical session or xvfb-run -a wish.
package require Tk 8.5
wm withdraw .
set native [file join [file dirname [info script]] .. native]
source -encoding utf-8 [file join $native explorer.tcl]
source -encoding utf-8 [file join $native editor.tcl]
foreach name {bcUI bcBold bcSmall bcMono} {
    font create $name {*}[font actual [expr {$name eq "bcMono" ? "TkFixedFont" : "TkDefaultFont"}]]
}

set events {}
proc bgerror {message} {puts stderr $::errorInfo; exit 1}
proc emit {action {value {}}} {lappend ::events [list $action $value]}
proc focusTask {} {}
proc check {condition} {
    if {![uplevel 1 [list expr $condition]]} {error "Editor check failed: $condition"}
}

proc runTests {} {
    wm geometry . 800x480
    if {[tk windowingsystem] eq "aqua"} {wm attributes . -alpha 0.01}
    pack [editor .ed] -fill both -expand 1
    wm deiconify .
    update idletasks
    set source "const x = 1;\nconsole.log(x);\n"
    set path {src/[set ::injected 1]; $x %W.ts}
    docAdd 0 $path $source
    update idletasks
    set t $::bcEditor::doc(0,t)
    check {![info exists ::injected]}
    check {[docText 0] eq $source && ![docDirty 0]}
    check {[.ed.bar.path.trail.folder cget -text] eq "src  \u203a  "}
    check {[.ed.bar.path.trail.name cget -text] eq [file tail $path]}
    check {[.ed.bar.path.state cget -text] eq "Sin cambios"}
    $t tag add sel 1.0 end
    check {[docSelection 0] eq $source}
    update
    check {$::selectionInfo eq "2 l\u00edneas"}
    $t tag remove sel 1.0 end
    update
    check {$::selectionInfo eq {}}
    check {[docVisible 0] eq $source}
    docTints 0 "0 5 3\n10 1 6\n13 7 4\n-1 3 1\n0 10000000 1"
    check {[$t tag ranges ink3] eq "1.0 1.5"}
    check {[$t tag ranges ink6] eq "1.10 1.11"}
    check {[$t tag ranges ink4] eq "2.0 2.7"}
    check {[$t tag ranges ink1] eq {}}
    $t insert 1.8 "more"
    update
    check {[.ed.bar.path.state cget -text] eq "Sin guardar"}
    docTints 0 "0 1 1"
    check {[$t tag ranges ink1] eq {}}
    check {[docDirty 0]}
    docUndo
    check {![docDirty 0]}
    docRedo
    check {[docDirty 0]}
    docSaved 0
    check {![docDirty 0]}
    docUndo
    check {[docDirty 0]}
    docRedo
    check {![docDirty 0]}
    # Restore the saved contents by typing, without using Undo.
    $t insert 1.0 x
    $t delete 1.0 1.1
    ::bcEditor::key 0 BackSpace
    after 400 {set ::settled 1}
    vwait ::settled
    check {![docDirty 0] && ![$t edit modified]}
    check {[.ed.bar.path.state cget -text] eq "Sin cambios"}
    docUndo
    check {[docDirty 0]}
    docRedo
    check {![docDirty 0]}
    $t tag add sel 1.0 1.5
    check {[docSelection 0] eq "const"}
    docFind
    check {[.ed.search.query get] eq "const"}
    .ed.search.replace insert end {let}
    ::bcEditor::replaceOne
    check {[string first "let x" [docText 0]] == 0}
    docUndo
    check {![docDirty 0]}
    .ed.search.query delete 0 end
    .ed.search.query insert end "CONSOLE"
    docNext
    check {[docSelection 0] eq "console"}
    .ed.search.query delete 0 end
    .ed.search.query insert end "co"
    ::bcEditor::layoutSearch .ed.search 260
    check {[dict get [grid info .ed.search.prev] -row] == 2}
    check {[dict get [grid info .ed.search.query] -columnspan] == 2}
    .ed.search.prev invoke
    check {[$t index sel.first] eq "1.0"}
    ::bcEditor::layoutSearch .ed.search 600
    check {[dict get [grid info .ed.search.prev] -row] == 0}
    check {[dict get [grid info .ed.search.query] -columnspan] == 1}
    docNext 1
    check {[$t index sel.first] eq "2.0"}
    update
    check {$::selectionInfo eq "1 l\u00ednea"}
    # Both widths keep the search text and all three actions reachable.
    foreach {width actionRow span} {260 2 2 800 0 1} {
        ::bcEditor::layoutSearch .ed.search $width
        check {[dict get [grid info .ed.search.prev] -row] == $actionRow}
        check {[dict get [grid info .ed.search.run0] -row] == $actionRow}
        check {[dict get [grid info .ed.search.query] -columnspan] == $span}
        check {[.ed.search.query get] eq "co"}
    }
    check {[bind .ed.search.prev <Escape>] eq [bind .ed.search.query <Escape>]}
    check {[bind .ed.search.prev <Escape>] ne {}}
    docGoto
    .ed.goto.line delete 0 end
    .ed.goto.line insert end 2
    ::bcEditor::go
    update idletasks
    check {[$t index insert] eq "2.0" && $::position eq "Ln 2   Col 1"}
    docExternal 0 1
    check {[.ed.bar.path.state cget -text] eq "Cambio externo"}
    docAdd 8 {letters.txt} {}
    markNew 8
    check {[.ed.bar.path.state cget -text] eq "Nuevo"}
    check {[docDirty 8]}
    docSaved 8
    check {[.ed.bar.path.state cget -text] eq "Sin cambios"}
    check {![docDirty 8]}
    set literal {[$v]; [set ::injected 1] | texto literal: á, 三, Γ}
    docLoad 8 $literal
    check {![docDirty 8] && [docText 8] eq $literal && ![info exists ::injected]}
    ::bcEditor::step -1
    check {[lindex $::events end] eq {select 0}}
    docShow 0
    docClose 0
    check {$::bcEditor::current eq "8"}
    docLoad 8 [string repeat x 100000]
    check {[string length [docVisible 8]] <= 24576}

    # Only the viewport and a small margin should be colored. A burst of
    # edits/scrolls queues one request, independent of machine or CI speed.
    docLoad 8 [string repeat "const a = 1;\n" 10000]
    set t $::bcEditor::doc(8,t)
    update idletasks
    for {set n 0} {$n < 30} {incr n} {
        $t yview scroll 2 units
        update idletasks
    }
    set jobs 0
    foreach id [after info] {
        if {[lindex [after info $id] 0] eq "::bcEditor::paint"} {incr jobs}
    }
    check {$jobs == 1}
    after 100 {set ::wait 1}
    vwait ::wait
    check {[lsearch -exact $::events {paint 8}] != -1}
    set gutter .ed.body.d8.lines
    set items [$gutter find all]
    check {[llength $items] > 2 && [llength $items] < 100}

    # Moving between two rows preserves all line numbers and allocates no
    # extra paint requests. Canvas IDs are monotonic, unlike item counts.
    set first [lindex [split [$t index @0,0] .] 0]
    set next [expr {$first+1}]
    for {set n 0} {$n < 100} {incr n} {
        $t mark set insert [expr {$first+$n%2}].0
        ::bcEditor::key 8 [expr {$n%2 ? "Down" : "Up"}]
        update idletasks
    }
    check {[$gutter find all] eq $items}
    check {[$gutter itemcget line$next -fill] eq "#6cdbb1"}
    check {[$gutter itemcget line$first -fill] ne "#6cdbb1"}
    check {$::bcEditor::paintJob eq {}}
    $t yview scroll 3 units
    update idletasks
    check {[$gutter find all] ne $items}
    set visible [string length [docVisible 8]]
    check {$visible > 0 && $visible < 2048}
    docClose 8
    check {$::bcEditor::current eq {} && $::selectionInfo eq {}}
    pack forget .ed
    pack [explorer .files] -fill both -expand 1
    set rows [list [list src 0 1 1] [list $path 1 0 0] [list README.md 0 0 0]]
    for {set n 0} {$n < 998} {incr n} {lappend rows [list src/test$n.ts 1 0 0]}
    showExplorer $rows README.md 1000 0
    update idletasks
    set items [.files.list find all]
    check {[.files.list itemcget hover -state] eq "hidden"}
    for {set n 0} {$n < 100} {incr n} {
        ::bcFiles::rollover 20 [expr {5 + ($n%2)*$::bcFiles::height}]
        update idletasks
    }
    check {[.files.list find all] eq $items}
    check {[.files.list itemcget hover -state] eq "normal"}
    check {[lindex [.files.list coords hover] 1] == $::bcFiles::height+1}
    ::bcFiles::rollover -1 -1
    check {[.files.list itemcget hover -state] eq "hidden"}
    ::bcFiles::scroll 1
    update idletasks
    check {[.files.list find all] ne $items}
    check {![info exists ::injected]}
    puts "Editor OK, Tk [package provide Tk], 10000 lines, $visible visible characters, $jobs paint request"
    puts "Canvas IDs stable over 100 caret moves and 100 hover changes in a 1000-file tree"
}

if {[catch {runTests} failure]} {
    puts stderr $::errorInfo
    exit 1
}
destroy .
exit 0
