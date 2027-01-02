# Blood owns files and document identity. Tk only owns the editor views.
namespace eval ::bcEditor {
    variable host
    variable current {}
    variable order {}
    variable doc
    variable frameJob {}
    variable paintJob {}
    variable matchCase 0
}

proc editor {w} {
    set ::bcEditor::host $w
    frame $w -bg #10141c
    frame $w.bar -bg #161b25
    canvas $w.bar.tabs -height 46 -width 1 -bg #161b25 -bd 0 -highlightthickness 0 -xscrollincrement 14
    pack $w.bar.tabs -fill both -expand 1
    bind $w.bar.tabs <Configure> {::bcEditor::revealTab}
    bind $w.bar.tabs <MouseWheel> {%W xview scroll [expr {%D > 0 ? -3 : 3}] units}
    bind $w.bar.tabs <Button-4> {%W xview scroll -3 units}
    bind $w.bar.tabs <Button-5> {%W xview scroll 3 units}
    # Keep the filename next to its folder even if the explorer is hidden.
    # Pack the state and filename first so deep paths yield space on the left.
    set path $w.bar.path
    frame $path -bg #151923 -padx 14 -pady 6
    label $path.state -font bcSmall -bg #151923 -padx 0
    frame $path.trail -bg #151923
    label $path.trail.folder -font bcSmall -bg #151923 -fg #9daec4 -anchor e -padx 0
    label $path.trail.name -font bcSmall -bg #151923 -fg #dbe3f0 -anchor w -padx 0
    pack $path.state -side right -padx {10 0}
    pack $path.trail.name -side right
    pack $path.trail.folder -side left
    pack $path.trail -side left
    pack $path -fill x
    frame $w.body -bg #10141c
    pack $w.body -fill both -expand 1
    ::bcEditor::makeSearch $w
    set intro $w.body.intro
    frame $intro -bg #10141c
    canvas $intro.logo -width 52 -height 58 -bg #10141c -bd 0 -highlightthickness 0
    $intro.logo create polygon 26 1 26 1 48 28 48 42 39 53 26 57 13 53 4 42 4 28 \
        -smooth 1 -fill #ff667d
    foreach x {21 31} d {-7 7} {
        $intro.logo create line $x 27 [expr {$x+$d}] 34 $x 41 -width 3 -fill white -joinstyle round
    }
    label $intro.title -text BloodCode -font bcBold -fg #e7edf6 -bg #10141c
    label $intro.subtitle -text "Abre un archivo para empezar" -font bcUI -fg #9daec4 -bg #10141c
    pack $intro.logo
    pack $intro.title -pady {10 2}
    pack $intro.subtitle -pady {0 22}
    foreach {name title key action} {open "Buscar archivo" Ctrl+P {side files show} new "Crear archivo" Ctrl+N {emit new}} {
        set row $intro.$name
        frame $row -bg #222a38 -cursor hand2 -pady 9 -padx 14 -takefocus 1
        label $row.text -text $title -anchor w -font bcUI -bg #222a38 -fg #e7edf6
        label $row.key -text $key -font bcSmall -bg #222a38 -fg #9daec4
        pack $row.key -side right -padx {42 0}
        pack $row.text -fill x -expand 1
        pack $row -fill x -pady 3
        foreach child [list $row $row.text $row.key] {bind $child <Button-1> $action}
        bind $row <Return> "$action; break"
        bind $row <Enter> [list $row.text configure -fg #6cdbb1]
        bind $row <Leave> [list $row.text configure -fg #e7edf6]
    }
    place $intro -relx .5 -rely .47 -anchor center
    return $w
}

proc ::bcEditor::pathBar {} {
    variable host
    variable current
    variable doc
    if {$current eq {}} return
    set path $host.bar.path
    set parts [split $doc($current,path) /]
    set folder [join [lrange $parts 0 end-1] "  ›  "]
    if {$folder ne ""} {append folder "  ›  "}
    $path.trail.folder configure -text $folder
    $path.trail.name configure -text [lindex $parts end]
    if {$doc($current,external)} {
        $path.state configure -text "Cambio externo" -fg #f4c279
    } elseif {$doc($current,new)} {
        $path.state configure -text "Nuevo" -fg #ff8295
    } elseif {[$doc($current,t) edit modified]} {
        $path.state configure -text "Sin guardar" -fg #ff8295
    } else {
        $path.state configure -text "Sin cambios" -fg #9daec4
    }
}

proc ::bcEditor::headers {} {
    variable host
    variable current
    variable doc
    variable order
    set c $host.bar.tabs
    if {![winfo exists $c]} return
    pathBar
    $c delete all
    set x 0
    set selected 0
    set right 0
    foreach id $order {
        set active [expr {$id eq $current}]
        set bg [expr {$active ? "#10141c" : "#161b25"}]
        set fg [expr {$active ? "#e7edf6" : "#9daec4"}]
        set name [lindex [split $doc($id,path) /] end]
        if {[string length $name] > 28} {set name "[string range $name 0 15]…[string range $name end-8 end]"}
        if {$doc($id,external)} {set name "! $name"; set fg #f4c279}
        set end [expr {$x+max(112, [font measure bcUI $name]+76)}]
        set label tab$id
        $c create rectangle $x 0 $end 46 -fill $bg -outline {} -tags $label
        set icon [::bcFiles::fileIcon $c $doc($id,path) [expr {$x+20}] 23]
        $c addtag $label withtag $icon
        $c create text [expr {$x+36}] 23 -text $name -anchor w -font bcUI -fill $fg -tags $label
        $c create line $end 0 $end 46 -fill #2e3748
        if {$active} {
            $c create rectangle $x 0 $end 3 -outline {} -fill #ff667d -tags $label
            set selected $x
            set right $end
        }
        set center [expr {$end-18}]
        set close close$id
        $c create rectangle [expr {$center-11}] 10 [expr {$center+11}] 36 -outline {} -fill $bg -tags $close
        if {$doc($id,new) || [$doc($id,t) edit modified]} {
            $c create oval [expr {$center-3}] 20 [expr {$center+3}] 26 -fill #ff667d -outline {} -tags $close
        } else {
            foreach y {19 27} {
                $c create line [expr {$center-4}] $y [expr {$center+4}] [expr {46-$y}] \
                    -fill #9daec4 -width 1.5 -tags $close
            }
        }
        $c bind $label <Button-1> [list emit select $id]
        $c bind $label <Button-2> [list emit close $id]
        $c bind $close <Button-1> [list emit close $id]
        $c bind $close <Enter> [list $c configure -cursor hand2]
        $c bind $close <Leave> [list $c configure -cursor {}]
        set x $end
    }
    $c configure -scrollregion [list 0 0 $x 46]
    variable tabRange
    set tabRange [list $selected $right $x]
    revealTab
}

proc ::bcEditor::revealTab {} {
    variable host
    variable tabRange
    if {![info exists tabRange]} return
    lassign $tabRange selected right x
    set c $host.bar.tabs
    if {$x <= [winfo width $c]} return
    if {$selected < [$c canvasx 0]} {
        $c xview moveto [expr {double($selected)/$x}]
    } elseif {$right > [$c canvasx [winfo width $c]]} {
        $c xview moveto [expr {double($right-[winfo width $c]+7)/$x}]
    }
}

proc docAdd {id relative text} {
    variable ::bcEditor::host
    variable ::bcEditor::doc
    variable ::bcEditor::order
    if {![regexp {^[0-9]+$} $id] || [info exists doc($id,t)]} return
    set view $host.body.d$id
    frame $view -bg #10141c
    set t $view.text
    set doc($id,t) $t
    set doc($id,path) $relative
    lappend order $id
    canvas $view.lines -bg #10141c -width 54 -height 1 -highlightthickness 0 -bd 0
    ttk::scrollbar $view.y -orient vertical -command [list $t yview]
    ttk::scrollbar $view.x -orient horizontal -command [list $t xview]
    text $t -wrap none -font bcMono -width 1 -height 1 -bd 0 -highlightthickness 0 \
        -insertbackground #ff667d -insertwidth 2 -bg #10141c -fg #e7edf6 -selectbackground #354d68 \
        -selectforeground white -padx 12 -pady 12 -spacing1 1 -spacing3 1 -tabs [font measure bcMono "    "] \
        -undo 1 -maxundo 1000 -autoseparators 1 -exportselection 0 \
        -yscrollcommand [list ::bcEditor::scrolled $id $view.y] -xscrollcommand [list ::bcEditor::scrollbar $view.x]
    grid $view.lines $t $view.y -sticky nsew
    grid $view.x -row 1 -column 1 -sticky ew
    grid columnconfigure $view 1 -weight 1
    grid rowconfigure $view 0 -weight 1
    $t tag configure activeLine -background #1a2533
    foreach ink {1 2 3 4 5 6 7} color {#9daec4 #6cdbb1 #ff7187 #80baff #c5a7ff #efbc77 #63c8d9} {
        $t tag configure ink$ink -foreground $color
    }
    $t tag raise sel
    bind $t <KeyPress> [list ::bcEditor::key $id %K]
    bind $t <Configure> [list ::bcEditor::queue $id 1]
    foreach event {<<Paste>> <<Cut>> <<Clear>>} {
        bind $t $event [list ::bcEditor::editing $id]
    }
    foreach event {<ButtonRelease-1> <KeyRelease> <FocusIn> <<Selection>>} {
        bind $t $event [list ::bcEditor::queue $id 0]
    }
    bind $t <<Modified>> [list ::bcEditor::modified $id]
    foreach {key action} {z docUndo y docRedo f docFind g docGoto p {side files show} l {side agents show}} {
        bind $t <Control-$key> "$action; break"
    }
    foreach {key action} {s save n new w close} {
        bind $t <Control-$key> "[list emit $action $id]; break"
    }
    bind $t <Control-a> {%W tag add sel 1.0 end-1c; break}
    bind $t <Control-Tab> {::bcEditor::step 1; break}
    bind $t <Control-Shift-Tab> {::bcEditor::step -1; break}
    if {[tk windowingsystem] eq "x11"} {
        bind $t <Control-ISO_Left_Tab> {::bcEditor::step -1; break}
    }
    docLoad $id $text
    docShow $id
}

proc ::bcEditor::step {delta} {
    variable current
    variable order
    if {[llength $order] < 2} return
    set next [expr {([lsearch -exact $order $current] + $delta) % [llength $order]}]
    emit select [lindex $order $next]
}

proc docShow {id} {
    variable ::bcEditor::host
    variable ::bcEditor::doc
    variable ::bcEditor::current
    if {![info exists doc($id,t)]} return
    if {$current eq $id} {focusEditor; return}
    if {$current ne {}} {pack forget $host.body.d$current}
    set current $id
    place forget $host.body.intro
    if {[winfo manager $host.bar] eq {}} {pack $host.bar -side top -fill x -before $host.body}
    pack $host.body.d$id -fill both -expand 1
    ::bcEditor::headers
    focusEditor
    ::bcEditor::queue $id 1
}

proc docClose {id} {
    variable ::bcEditor::host
    variable ::bcEditor::doc
    variable ::bcEditor::current
    variable ::bcEditor::order
    set i [lsearch -exact $order $id]
    if {$i < 0} return
    set order [lreplace $order $i $i]
    after cancel [list ::bcEditor::checkSaved $id]
    destroy $host.body.d$id
    array unset doc "$id,*"
    if {$current ne $id} {::bcEditor::headers; return}
    set current {}
    if {[llength $order]} {
        docShow [lindex $order [expr {min($i,[llength $order]-1)}]]
    } else {
        pack forget $host.bar $host.search $host.goto
        set ::position {}
        set ::selectionInfo {}
        place $host.body.intro -relx .5 -rely .47 -anchor center
    }
}

proc docLoad {id text} {
    variable ::bcEditor::doc
    set t $doc($id,t)
    set doc($id,loading) 1
    $t configure -undo 0
    $t delete 1.0 end
    $t insert 1.0 $text
    $t mark set insert 1.0
    $t configure -undo 1
    $t edit reset
    $t edit modified 0
    $t yview moveto 0
    $t xview moveto 0
    set doc($id,base) $text
    set doc($id,last) [$t index end-1c]
    set doc($id,external) 0
    set doc($id,new) 0
    set doc($id,visible) {}
    set doc($id,margin) {}
    set doc($id,line) 0
    set doc($id,loading) 0
    ::bcEditor::modified $id
}

proc markNew {id} {
    set ::bcEditor::doc($id,new) 1
    ::bcEditor::headers
}
proc docText {id} {return [$::bcEditor::doc($id,t) get 1.0 end-1c]}
proc docSelection {id} {
    set t $::bcEditor::doc($id,t)
    if {![llength [$t tag ranges sel]]} {return {}}
    # Tk keeps a synthetic final newline that is never part of the file.
    if {[$t compare sel.last > end-1c]} {return [$t get sel.first end-1c]}
    return [$t get sel.first sel.last]
}
proc docDirty {id} {
    variable ::bcEditor::doc
    set t $doc($id,t)
    if {$doc($id,new)} {return 1}
    if {![$t edit modified]} {return 0}
    return [expr {[docText $id] ne $doc($id,base)}]
}
proc docSaved {id} {
    variable ::bcEditor::doc
    set doc($id,base) [docText $id]
    set doc($id,last) [$doc($id,t) index end-1c]
    set doc($id,new) 0
    set doc($id,external) 0
    $doc($id,t) edit separator
    $doc($id,t) edit modified 0
    ::bcEditor::headers
}
proc docExternal {id flag} {
    if {$::bcEditor::doc($id,external) eq $flag} return
    set ::bcEditor::doc($id,external) $flag
    ::bcEditor::headers
}
proc focusEditor {} {
    set id $::bcEditor::current
    if {$id ne {}} {focus $::bcEditor::doc($id,t)}
}
proc ::bcEditor::history {direction} {
    variable current
    variable doc
    if {$current eq {}} return
    set t $doc($current,t)
    if {[catch {$t edit $direction}]} return
    $t see insert
    editing $current
}
proc docUndo {} {::bcEditor::history undo}
proc docRedo {} {::bcEditor::history redo}

# Keep the event loop responsive. Redraw only the visible line numbers and
# coalesce repeated keystrokes and scrolling into a bounded paint request.
proc ::bcEditor::modified {id} {
    variable doc
    if {![info exists doc($id,t)] || $doc($id,loading)} return
    headers
    queue $id 1
}
# A manual reversal can leave Tk's modified bit set. Compare only after
# typing stops, and skip reading the buffer when its end has moved.
proc ::bcEditor::checkSaved {id} {
    variable doc
    set t $doc($id,t)
    if {[$t edit modified] && [$t index end-1c] eq $doc($id,last) && ![docDirty $id]} {
        $t edit modified 0
    }
}
proc ::bcEditor::editing {id} {
    set verify [list ::bcEditor::checkSaved $id]
    after cancel $verify
    after 350 $verify
    queue $id 1
}
proc ::bcEditor::key {id key} {
    # Navigation updates the caret. A changed viewport schedules its own
    # highlight request through scrolled, even for Page Up/Down.
    if {$key in {Left Right Up Down Home End Prior Next Shift_L Shift_R Control_L Control_R}} {
        queue $id 0
    } else {
        editing $id
    }
}
proc ::bcEditor::scrollbar {bar first last} {
    if {$first <= 0.0 && $last >= 1.0} {
        if {[winfo manager $bar] ne {}} {grid remove $bar}
    } else {
        if {[winfo manager $bar] eq ""} {grid $bar}
        $bar set $first $last
    }
}
proc ::bcEditor::scrolled {id bar first last} {
    ::bcEditor::scrollbar $bar $first $last
    queue $id 1
}
proc ::bcEditor::queue {id paint} {
    variable current
    variable frameJob
    variable paintJob
    if {$id ne $current} return
    if {$frameJob eq {}} {set frameJob [after idle ::bcEditor::lines]}
    if {$paint && $paintJob eq {}} {set paintJob [after 45 ::bcEditor::paint]}
}
proc ::bcEditor::paint {} {
    variable current
    variable paintJob
    set paintJob {}
    if {$current ne {}} {emit paint $current}
}
proc ::bcEditor::lines {} {
    variable current
    variable frameJob
    variable doc
    set frameJob {}
    if {$current eq {}} return
    set t $doc($current,t)
    if {![winfo exists $t]} return
    set gutter [winfo parent $t].lines
    lassign [split [$t index insert] .] line col
    set ::position "Ln $line   Col [expr {$col+1}]"
    set selection {}
    if {[llength [$t tag ranges sel]] && [$t compare sel.first < end-1c]} {
        set end [expr {[$t compare sel.last > end-1c] ? "end-1c" : "sel.last"}]
        set a [lindex [split [$t index sel.first] .] 0]
        set b [lindex [split [$t index "$end - 1c"] .] 0]
        set selection [expr {$a == $b ? "1 línea" : "[expr {$b-$a+1}] líneas"}]
    }
    if {![info exists ::selectionInfo] || $selection ne $::selectionInfo} {set ::selectionInfo $selection}
    set stop [$t index "$line.end + 1c"]
    if {[$t tag ranges activeLine] ne [list $line.0 $stop]} {
        $t tag remove activeLine 1.0 end
        $t tag add activeLine $line.0 $stop
    }
    set last [lindex [split [$t index end-1c] .] 0]
    set width [expr {max(52, [font measure bcMono $last]+24)}]
    if {[$gutter cget -width] != $width} {$gutter configure -width $width}
    set first [lindex [split [$t index @0,0] .] 0]
    set bottom [winfo height $t]
    # With wrap disabled and a single font the visible rows are determined
    # by the first line, its pixel offset and the viewport. Moving the caret
    # alone should never allocate another canvas item.
    set old $doc($current,line)
    set doc($current,line) $line
    set layout [list $first [lindex [$t dlineinfo $first.0] 1] $bottom $last $width]
    if {$layout eq $doc($current,margin)} {
        if {$line != $old} {
            $gutter itemconfigure line$old -fill #8797af
            $gutter itemconfigure line$line -fill #6cdbb1
        }
        return
    }
    set doc($current,margin) $layout
    $gutter delete all
    set ascent [font metrics bcMono -ascent]
    for {set n $first} {$n <= $last} {incr n} {
        set box [$t dlineinfo $n.0]
        if {$box eq {}} break
        lassign $box x y w h baseline
        if {$y >= $bottom} break
        $gutter create text [expr {$width-10}] [expr {$y+$baseline-$ascent}] \
            -text $n -font bcMono -anchor ne -tags line$n -fill [expr {$n == $line ? "#6cdbb1" : "#8797af"}]
    }
    $gutter create line [expr {$width-1}] 0 [expr {$width-1}] $bottom -fill #263043
}

# UTF-16 offsets refer to exactly this slice. Bound the amount sent to the
# highlighter even when the document contains a single, very long line.
proc docVisible {id} {
    variable ::bcEditor::doc
    if {![info exists doc($id,t)]} {return {}}
    set t $doc($id,t)
    set top [$t index @0,0]
    set height [winfo height $t]
    set first [$t index "$top linestart - 8 lines"]
    set limit [$t index "$first + 24576 chars"]
    if {[$t compare $top >= $limit]} {
        set first [$t index "$top - 512 chars"]
        set limit [$t index "$first + 24576 chars"]
    }
    set last [$t index "@0,$height + 8 lines lineend"]
    if {$height <= 1} {set last [$t index "60.end"]}
    if {[$t compare $last > end-1c]} {set last [$t index end-1c]}
    if {[$t compare $last > $limit]} {set last $limit}
    set doc($id,start) $first
    set doc($id,end) $last
    set doc($id,visible) [$t get $first $last]
    return $doc($id,visible)
}

proc docTints {id data} {
    variable ::bcEditor::doc
    if {![info exists doc($id,start)]} return
    set t $doc($id,t)
    set first $doc($id,start)
    if {[$t get $first $doc($id,end)] ne $doc($id,visible)} return
    set length [string length $doc($id,visible)]
    foreach row [split $data \n] {
        if {[scan $row {%d %d %d} offset n ink] != 3 || $offset < 0 || $n < 1 ||
            $offset+$n > $length || $ink < 1 || $ink > 7} continue
        lappend ranges($ink) "$first + $offset chars" "$first + [expr {$offset+$n}] chars"
    }
    for {set ink 1} {$ink <= 7} {incr ink} {
        $t tag remove ink$ink 1.0 end
        if {[info exists ranges($ink)]} {$t tag add ink$ink {*}$ranges($ink)}
    }
}

proc ::bcEditor::makeSearch {w} {
    foreach panel {search goto} {
        frame $w.$panel -bg #161b25 -padx 10 -pady 5
        grid columnconfigure $w.$panel 1 -weight 1
    }
    foreach {p n key title action command} {
        search 0 query Buscar Siguiente docNext
        search 1 replace Sustituir Reemplazar ::bcEditor::replaceOne
        goto 0 line Línea Ir ::bcEditor::go
    } {
        set f $w.$p
        label $f.label$n -text $title -bg #161b25 -fg #9daec4 -font bcSmall -anchor w
        entry $f.$key -width 6 -font bcUI -fg #e7edf6 -bg #10141c -insertbackground #ff667d \
            -highlightbackground #2e3748 -highlightcolor #6cdbb1 -highlightthickness 1 \
            -relief flat -bd 3 -exportselection 0
        ttk::button $f.run$n -text $action -command $command
        grid $f.label$n -row $n -column 0 -sticky ew -padx {0 8}
        grid $f.$key -row $n -column 1 -sticky ew -pady 3
        grid $f.run$n -row $n -column 2 -sticky ew -padx 6
        bind $f.$key <Return> "$command; break"
        if {$p eq "search"} {bind $f.$key <Shift-Return> {docNext 1; break}}
    }
    foreach p {search goto} {
        ttk::button $w.$p.dismiss -text "×" -width 2 -command ::bcEditor::hideSearch
        grid $w.$p.dismiss -row 0 -column 3 -sticky ew
    }
    ttk::checkbutton $w.search.case -text Aa -variable ::bcEditor::matchCase
    ttk::button $w.search.prev -text Anterior -command {docNext 1} -width 0
    $w.search.run0 configure -width 0
    $w.search.run1 configure -width 0
    foreach panel {search goto} {
        foreach child [winfo children $w.$panel] {
            bind $child <Escape> {::bcEditor::hideSearch; break}
        }
    }
    bind $w.search <Configure> {::bcEditor::layoutSearch %W %w}
    layoutSearch $w.search 500
}

proc ::bcEditor::layoutSearch {f width} {
    # On a narrow split move the actions below both inputs. Leave labels,
    # focus order and the close button accessible down to a 260 px column.
    set compact [expr {$width < 420}]
    if {[grid info $f.prev] ne {} && ([dict get [grid info $f.prev] -row] == 2) == $compact} return
    set style [expr {$compact ? "Compact.TButton" : "TButton"}]
    foreach button {prev run0 run1} {$f.$button configure -style $style}
    if {$compact} {
        grid $f.query -columnspan 2
        grid $f.replace -columnspan 2
        grid $f.dismiss -column 3
        grid $f.case -row 1 -column 3
        grid $f.prev -row 2 -column 0 -sticky ew -padx 1
        grid $f.run0 -row 2 -column 1 -sticky ew -padx 1
        grid $f.run1 -row 2 -column 2 -columnspan 2 -sticky ew -padx 1
    } else {
        grid $f.query -columnspan 1
        grid $f.replace -columnspan 1
        grid $f.dismiss -column 4
        grid $f.case -row 1 -column 4
        grid $f.prev -row 0 -column 2 -sticky ew -padx {6 0}
        grid $f.run0 -row 0 -column 3 -sticky ew -padx 6
        grid $f.run1 -row 1 -column 2 -columnspan 2 -sticky ew -padx 6
    }
}

proc ::bcEditor::hideSearch {} {
    variable host
    pack forget $host.search $host.goto
    focusEditor
}

proc ::bcEditor::openBar {panel field value} {
    variable host
    hideSearch
    set f $host.$panel
    pack $f -before $host.body -side top -fill x
    if {$value ne {}} {
        $f.$field delete 0 end
        $f.$field insert 0 $value
    }
    focus $f.$field
    $f.$field selection range 0 end
}

proc docFind {} {
    set id $::bcEditor::current
    if {$id eq {}} return
    set t $::bcEditor::doc($id,t)
    set value {}
    if {[llength [$t tag ranges sel]] && [$t compare sel.last <= "sel.first + 1024 chars"]} {
        set value [docSelection $id]
        if {[string first "\n" $value] >= 0} {set value {}}
    }
    ::bcEditor::openBar search query $value
}

proc docNext {{backward 0}} {
    set id $::bcEditor::current
    if {$id eq {}} return
    set t $::bcEditor::doc($id,t)
    set needle [$::bcEditor::host.search.query get]
    if {$needle eq {}} {docFind; return}
    set at insert
    if {[llength [$t tag ranges sel]]} {set at [expr {$backward ? "sel.first" : "sel.last"}]}
    set options [list -exact -count length]
    if {$backward} {lappend options -backwards}
    if {!$::bcEditor::matchCase} {lappend options -nocase}
    set match [$t search {*}$options -- $needle $at]
    if {$match eq {}} {set ::status "Sin coincidencias"; return}
    $t tag remove sel 1.0 end
    $t tag add sel $match "$match + $length chars"
    set ::status "Coincidencia en la línea [lindex [split $match .] 0]"
    $t mark set insert "$match + $length chars"
    $t see insert
    ::bcEditor::queue $id 0
}

proc ::bcEditor::replaceOne {} {
    variable current
    variable doc
    variable host
    variable matchCase
    if {$current eq {}} return
    set needle [$host.search.query get]
    set selected [docSelection $current]
    if {$needle eq {} || ($matchCase && $selected ne $needle) ||
            ![string equal -nocase $needle $selected]} {docNext; return}
    set t $doc($current,t)
    $t edit separator
    $t replace sel.first sel.last [$host.search.replace get]
    $t edit separator
    $t tag remove sel 1.0 end
    editing $current
    docNext
}

proc docGoto {} {
    set id $::bcEditor::current
    if {$id eq {}} return
    set line [lindex [split [$::bcEditor::doc($id,t) index insert] .] 0]
    ::bcEditor::openBar goto line $line
}

proc ::bcEditor::go {} {
    variable host
    variable current
    variable doc
    if {$current eq {}} return
    set t $doc($current,t)
    set value [string trim [$host.goto.line get]]
    set last [lindex [split [$t index end-1c] .] 0]
    if {![regexp {^[0-9]{1,9}$} $value] || [scan $value %d line] != 1 || $line < 1 || $line > $last} {
        set ::status "Elige una línea entre 1 y $last"
        return
    }
    $t tag remove sel 1.0 end
    $t mark set insert $line.0
    $t see insert
    hideSearch
    queue $current 0
}
