# One canvas per project. Its display list contains only the visible rows.
namespace eval ::bcFiles {
    variable pane
    variable rows {}
    variable active {}
    variable query {}
    variable filterJob {}
    variable painting {}
    variable selected -1
    variable hover -1
    variable first 0
    variable height 28
    variable drag {}
    variable searchPending 0
    variable queryChanged 0
    variable location {}
}

proc explorer {w} {
    set ::bcFiles::pane $w
    frame $w -width 224 -background #17191f
    pack propagate $w 0
    frame $w.head -background #17191f -height 46
    pack propagate $w.head 0
    label $w.head.title -text Explorador -font bcBold -background #17191f -foreground #e7eaf0 -padx 0
    pack $w.head.title -side left -padx 14
    foreach {action gap} {refresh {0 10} new {0 0}} {
        set c $w.head.$action
        canvas $c -width 26 -height 26 -background #17191f -highlightthickness 0 -takefocus 1 -cursor hand2
        if {$action eq "new"} {
            $c create line 7 13 19 13 -fill #adb7c6 -width 2
            $c create line 13 7 13 19 -fill #adb7c6 -width 2
        } else {
            $c create arc 7 7 19 19 -style arc -outline #adb7c6 -width 2 -start 60 -extent 290
            $c create polygon 14 5 20 8 15 11 -fill #adb7c6
        }
        bind $c <Enter> {%W configure -background #2b303a}
        bind $c <Leave> {%W configure -background #17191f}
        bind $c <FocusIn> {%W configure -background #2b303a}
        bind $c <FocusOut> {%W configure -background #17191f}
        foreach event {<Button-1> <Return> <space>} {bind $c $event [list emit $action]}
        pack $c -side right -padx $gap
    }
    pack $w.head -side top -fill x

    frame $w.search -background #2b303a -height 32
    pack propagate $w.search 0
    set s $w.search.field
    frame $s -background #111318
    canvas $s.glass -height 24 -width 29 -background #111318 -highlightthickness 0
    $s.glass create oval 8 6 17 15 -outline #939daf -width 1
    $s.glass create line 16 14 21 19 -width 2 -fill #939daf
    label $s.key -text Ctrl+P -font bcSmall -foreground #939daf -background #111318 -padx 7
    entry $s.input -textvariable ::bcFiles::query -background #111318 -foreground #e7eaf0 \
        -insertbackground #6cdbb1 -selectbackground #37445a -selectforeground #e7eaf0 \
        -relief flat -borderwidth 0 -highlightthickness 0 -width 1 -font bcUI
    label $s.hint -text "Buscar archivo" -font bcUI -background #111318 -foreground #939daf -padx 0
    foreach part {glass hint key} {bind $s.$part <Button-1> {focusFiles}}
    bind $s.input <FocusIn> {::bcFiles::inputStyle}
    bind $s.input <FocusOut> {::bcFiles::inputStyle}
    bind $s <Configure> {::bcFiles::inputStyle}
    pack $s.glass -side left
    pack $s.input -side left -fill both -expand 1 -padx {1 5}
    pack $s -fill both -expand 1 -padx 1 -pady 1
    pack $w.search -side top -fill x -padx 14 -pady {0 10}

    label $w.count -font bcSmall -text "Leyendo proyecto…" -foreground #939daf \
        -anchor w -padx 14 -pady 8 -background #17191f
    pack $w.count -side bottom -fill x
    frame $w.line -background #2b303a -height 1
    pack $w.line -side bottom -fill x

    set c $w.list
    canvas $c -background #17191f -highlightthickness 0 -takefocus 1
    pack $c -fill both -expand 1
    bind $c <Configure> {::bcFiles::redraw}
    bind $c <FocusIn> {::bcFiles::redraw}
    bind $c <FocusOut> {::bcFiles::redraw}
    bind $c <Motion> {::bcFiles::rollover %x %y}
    bind $c <Leave> {::bcFiles::rollover -1 -1}
    bind $c <ButtonPress-1> {::bcFiles::click %x %y}
    bind $c <B1-Motion> {::bcFiles::dragTo %y}
    bind $c <ButtonRelease-1> {set ::bcFiles::drag {}}
    bind $c <MouseWheel> {::bcFiles::wheel %D}
    if {[tk windowingsystem] eq "x11"} {
        bind $c <Button-4> {::bcFiles::scroll -3}
        bind $c <Button-5> {::bcFiles::scroll 3}
    }
    foreach target [list $c $s.input] {
        bind $target <Up> {::bcFiles::step -1; break}
        bind $target <Down> {::bcFiles::step 1; break}
        bind $target <Prior> {::bcFiles::step [expr {-[::bcFiles::page]}]; break}
        bind $target <Next> {::bcFiles::step [::bcFiles::page]; break}
        bind $target <Return> {::bcFiles::activate; break}
        bind $target <Escape> {set ::bcFiles::query {}; focusEditor; break}
    }
    bind $c <Home> {::bcFiles::step -100000; break}
    bind $c <End> {::bcFiles::step 100000; break}
    trace add variable ::bcFiles::query write ::bcFiles::changed
    bind $w <Destroy> {::bcFiles::cleanup}
    return $w
}

proc ::bcFiles::cleanup {} {
    variable filterJob
    variable painting
    trace remove variable ::bcFiles::query write ::bcFiles::changed
    after cancel $filterJob
    after cancel $painting
}

proc focusFiles {} {
    set input $::bcFiles::pane.search.field.input
    focus $input
    $input selection range 0 end
    $input icursor end
}

proc ::bcFiles::inputStyle {} {
    variable pane
    variable query
    set s $pane.search.field
    set focused [expr {[focus] eq "$s.input"}]
    $pane.search configure -background [expr {$focused ? "#6cdbb1" : "#2b303a"}]
    if {!$focused && $query eq ""} {
        place $s.hint -in $s.input -x 0 -rely 0.5 -anchor w
        if {[winfo width $s] >= 183} {
            place $s.key -relx 1 -rely 0.5 -anchor e
            return
        }
    } else {
        place forget $s.hint
    }
    place forget $s.key
}

proc ::bcFiles::changed {args} {
    variable filterJob
    variable queryChanged
    variable query
    inputStyle
    set queryChanged 1
    after cancel $filterJob
    set filterJob [after [expr {$query eq "" ? 0 : 55}] ::bcFiles::sendFilter]
}

proc ::bcFiles::sendFilter {} {
    variable query
    variable filterJob
    variable searchPending
    set filterJob {}
    incr searchPending
    emit filter $query
}

proc showExplorer {rows current count partial} {
    ::bcFiles::install $rows $current $count $partial
}

proc ::bcFiles::install {data current count partial} {
    variable pane
    variable rows
    variable active
    variable first
    variable selected
    variable height
    variable hover
    variable query
    variable queryChanged
    variable filterJob
    variable searchPending
    variable location
    set last [lindex $rows $selected 0]
    set rows $data
    set location {}
    set active $current
    set hover -1
    if {$searchPending > 0} {incr searchPending -1}
    set filtering [expr {[string trim $query] ne ""}]
    set height [expr {$filtering ? 41 : 28}]
    if {$queryChanged} {
        set first 0
        set selected [expr {$filtering && [llength $rows] ? 0 : [locate $active]}]
        if {!$filtering} {reveal}
        if {!$searchPending && $filterJob eq ""} {set queryChanged 0}
    } else {
        set selected [locate $last]
        if {$selected == -1} {set selected [locate $active]; reveal}
    }
    set summary "$count archivos"
    if {$count == 1} {set summary "1 archivo"}
    if {$filtering} {
        set n [llength $rows]
        set summary [expr {$n == 300 ? "Primeros 300 resultados" : "$n de $count archivos"}]
    }
    if {$partial} {append summary " · Parcial"}
    $pane.count configure -text $summary
    redraw
}

proc selectFile {relative} {
    set ::bcFiles::active $relative
    set ::bcFiles::selected [::bcFiles::locate $relative]
    ::bcFiles::reveal
    ::bcFiles::redraw
}

# Native list search skips Tcl-level work per file. Cache only accessed paths.
proc ::bcFiles::locate {path} {
    variable rows
    variable location
    if {$path eq ""} {return -1}
    if {![dict exists $location $path]} {
        dict set location $path [lsearch -exact -index 0 $rows $path]
    }
    return [dict get $location $path]
}

proc ::bcFiles::page {} {
    variable pane
    variable height
    return [expr {max(1,[winfo height $pane.list] / $height)}]
}

proc ::bcFiles::reveal {} {
    variable first
    variable selected
    if {$selected < 0} return
    set first [expr {max($selected - [page] + 1, min($first,$selected))}]
}

proc ::bcFiles::step {n} {
    variable selected
    variable rows
    variable hover
    if {![llength $rows]} return
    set selected [expr {max(0, min([llength $rows]-1, $selected + $n))}]
    set hover -1
    reveal
    redraw
}

proc ::bcFiles::activate {} {
    variable selected
    variable rows
    variable queryChanged
    if {$queryChanged || $selected < 0 || $selected >= [llength $rows]} return
    lassign [lindex $rows $selected] path depth folder expanded
    if {$folder} {emit toggle $path} else {emit open $path}
}

proc ::bcFiles::scroll {n} {
    variable first
    variable rows
    variable hover
    set first [expr {max(0,min([llength $rows]-[page],$first+$n))}]
    set hover -1
    redraw
}

proc ::bcFiles::wheel {delta} {
    if {[tk windowingsystem] eq "win32"} {set delta [expr {3.0 * $delta / 120}]}
    if {$delta} {scroll [expr {$delta > 0 ? -int(ceil($delta)) : int(ceil(-$delta))}]}
}

proc ::bcFiles::rollover {x y} {
    variable pane
    variable height
    variable first
    variable hover
    set i [expr {$x < 0 || $x > [winfo width $pane.list]-9 ? -1 : $first+$y/$height}]
    if {$hover != $i} {set hover $i; redraw}
}

proc ::bcFiles::click {x y} {
    variable pane
    variable selected
    variable first
    variable height
    variable rows
    variable drag
    focus $pane.list
    if {$x >= [winfo width $pane.list]-9 && [llength $rows] > [page]} {
        lassign [$pane.list coords thumb] x0 y0 x1 y1
        if {$y0 eq ""} return
        if {$y < $y0} {scroll [expr {-[page]}]} elseif {$y > $y1} {
            scroll [page]
        } else {set drag [list $y $first [expr {max(1,[winfo height $pane.list]-$y1+$y0)}]]}
        return
    }
    set selected [expr {$first+$y/$height}]
    redraw
    activate
}

proc ::bcFiles::dragTo {y} {
    variable rows
    variable drag
    variable first
    if {$drag eq ""} return
    lassign $drag start row pixels
    scroll [expr {$row-$first+round(($y-$start)*([llength $rows]-[page])/$pixels)}]
}

proc ::bcFiles::fileIcon {c path x y} {
    set ext [string tolower [string range $path [expr {[string last . $path]+1}] end]]
    switch -- $ext {
        js - jsx - mjs {set icon JS; set ink #e6c568}
        ts - tsx {set icon TS; set ink #72b2f7}
        json - jsonc {set icon "\{\}"; set ink #e3bc70}
        css - scss - sass {set icon "#"; set ink #bba1f3}
        html - htm - xml - svg {set icon "<>"; set ink #f6986d}
        md - mdx {set icon M; set ink #8bbbf1}
        py {set icon Py; set ink #a5cceb}
        java {set icon J; set ink #f6986d}
        c - h {set icon C; set ink #77b9fa}
        cpp - hpp - cc {set icon C+; set ink #77b9fa}
        rs {set icon Rs; set ink #f6986d}
        go {set icon Go; set ink #75d6d9}
        sh - ps1 {set icon ">_"; set ink #6cdbb1}
        yml - yaml - toml {set icon Y; set ink #bd9fec}
        blood {set icon B; set ink #ff667d}
        default {set icon "≡"; set ink #939daf}
    }
    return [$c create text $x $y -font bcSmall -text $icon -fill $ink]
}

proc ::bcFiles::folderIcon {c x y expanded} {
    set color [expr {$expanded ? "#9cc4ea" : "#909db7"}]
    if {$expanded} {
        $c create line -5 -2 -2 1 1 -2 -fill $color -width 1.5 -tags icon
    } else {
        $c create line -4 -4 0 0 -4 4 -fill $color -width 1.5 -tags icon
    }
    $c create polygon 6 -5 11 -5 13 -3 20 -3 20 5 6 5 -fill $color -tags icon
    if {$expanded} {
        $c create polygon 6 5 9 -1 23 -1 20 5 -fill $color -outline #17191f -tags icon
    }
    $c move icon $x $y
    $c dtag icon
}

proc ::bcFiles::redraw {} {
    variable painting
    if {$painting eq ""} {set painting [after idle ::bcFiles::draw]}
}

proc ::bcFiles::draw {} {
    variable painting
    variable pane
    variable rows
    variable active
    variable first
    variable hover
    variable selected
    variable height
    set painting {}
    set c $pane.list
    set w [winfo width $c]
    set h [winfo height $c]
    set n [llength $rows]
    set first [expr {max(0,min($n-[page],$first))}]
    $c delete all
    if {!$n} {
        set note [expr {$height == 28 ? "Sin archivos visibles" : "Sin resultados"}]
        $c create text 14 14 -anchor w -font bcUI -fill #939daf -text $note
        return
    }
    set end [expr {min($n,$first+[page]+1)}]
    for {set i $first} {$i < $end} {incr i} {
        lassign [lindex $rows $i] path depth folder expanded
        set top [expr {($i-$first)*$height}]
        set y [expr {$top+$height/2}]
        set x [expr {min(22+14*$depth,max(22,$w-110))}]
        set color #c2cad8
        set current [expr {$path eq $active && !$folder}]
        if {$current || $i == $selected || $i == $hover} {
            set bg [expr {$current ? "#2c3240" : "#212631"}]
            $c create rectangle 6 [expr {$top+1}] [expr {$w-7}] [expr {$top+$height-1}] -fill $bg -outline {}
            if {$current} {
                $c create rectangle 6 [expr {$top+5}] 8 [expr {$top+$height-5}] -outline {} -fill #ff667d
            }
            set color #e7eaf0
        }
        set split [string last / $path]
        set name [string range $path [expr {$split+1}] end]
        if {$folder} {
            folderIcon $c $x $y $expanded
            incr x 13
        } else {
            fileIcon $c $name $x $y
            if {$height > 28 && $split > 0} {
                incr y -8
                $c create text [expr {$x+16}] [expr {$y+17}] -anchor w -font bcSmall \
                    -text [string range $path 0 [expr {$split-1}]] -fill #939daf
            }
        }
        $c create text [expr {$x+16}] $y -anchor w -font bcUI -text $name -fill $color
    }
    # Reserve the right edge so long names cannot obscure the scroll thumb.
    $c create rectangle [expr {$w-7}] 0 $w $h -fill #17191f -outline {}
    if {$n > [page]} {
        set thumb [expr {max(24,$h*[page]/$n)}]
        set top [expr {($h-$thumb)*$first/($n-[page])}]
        $c create rectangle [expr {$w-5}] $top [expr {$w-2}] [expr {$top+$thumb}] \
            -fill #455062 -outline {} -tags thumb
    }
}
