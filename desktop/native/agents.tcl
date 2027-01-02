# Agent controls. Only explicit button and keyboard actions reach the host.
# Prompts, model IDs, answers and filenames are ordinary widget values.
namespace eval ::agentUI {
    variable pane
    variable task
    variable output
    variable programs {}
    variable names {{Claude Code} OpenCode Antigravity Codex {MrGreen · API directa}}
    variable catalog {mrgreen/lite mrgreen/code mrgreen/reason mrgreen/fast mrgreen/pro mrgreen/judge mrgreen/capable mrgreen/economy}
    variable busy 0
}

proc ::agentUI::spark {w color bg} {
    canvas $w -bg $bg -width 20 -height 20 -bd 0 -highlightthickness 0
    $w create polygon 8 2 10 8 16 10 10 12 8 18 6 12 0 10 6 8 -fill $color
    $w create line 16 1 16 6 -fill $color -width 1.5
    $w create line 13.5 3.5 18.5 3.5 -fill $color -width 1.5
}

proc ::agentUI::cyberColor {w color} {
    $w configure -bg $color
    foreach child [winfo children $w] {$child configure -bg $color}
}

proc ::agentUI::cyberButton {w} {
    set bg #18312c
    set mint #6cdbb1
    frame $w -bg $bg -takefocus 1 -cursor hand2 -highlightthickness 1 \
        -highlightbackground #26463e -highlightcolor $mint
    canvas $w.icon -width 20 -height 21 -bg $bg -highlightthickness 0 -bd 0
    $w.icon create line 10 1 18 4 17 12 14 17 10 20 6 17 3 12 2 4 10 1 \
        -fill $mint -width 1.7 -joinstyle round
    $w.icon create line 6 10 9 13 14 7 -fill $mint -width 1.8 -capstyle round
    label $w.title -text "MrGreen Cyber" -font bcBold -fg $mint -bg $bg -padx 0 -pady 0
    label $w.keys -text "Ctrl+Alt+U" -font bcSmall -fg #93bfaf -bg $bg -padx 0 -pady 0
    pack $w.icon -side left -padx {11 9} -pady 8
    pack $w.title -side left
    pack $w.keys -side right -padx 12
    foreach child [winfo children $w] {
        bindtags $child [linsert [bindtags $child] 0 $w]
    }
    bind $w <Enter> [list ::agentUI::cyberColor $w #204038]
    bind $w <Leave> [list ::agentUI::cyberColor $w $bg]
    bind $w <Button-1> [list focus $w]
    bind $w <ButtonRelease-1> {emit cyber}
    bind $w <Return> {emit cyber; break}
    bind $w <space> {emit cyber; break}
}

proc ::agentUI::providerChanged {} {
    variable pane
    variable catalog
    variable programs
    set field $pane.fields
    set ::provider [$field.provider current]
    set direct [expr {$::provider == 4}]
    set models {}
    if {$direct} {
        set models $catalog
        grid remove $field.binary
    } else {
        if {$::provider == 0} {set models [linsert [lrange $catalog 0 2] end {}]}
        grid $field.binary
    }
    $field.model configure -values $models -state [expr {$direct ? "readonly" : "normal"}]
    set ::model [lindex $models 0]
    set exe ""
    if {[dict exists $programs $::provider]} {set exe [dict get $programs $::provider]}
    agentBinary $exe
    set ::edit 0
    set ::attach 0
    ::agentUI::permissions
}

proc ::agentUI::permissions {args} {
    variable pane
    if {![winfo exists $pane.options]} {return}
    set lite [expr {$::model eq "mrgreen/lite"}]
    set paid [expr {$::provider == 4 || ($::provider == 0 && $::model in {mrgreen/code mrgreen/reason})}]
    if {$lite} {
        set info "Sin clave   ·   Lite pendiente de activación"
    } elseif {$paid} {
        set info "Clave de MrGreen por tarea"
    } elseif {$::model eq ""} {
        set info "Sesión de la CLI   ·   Modelo predeterminado"
    } else {
        set info "Sesión configurada en la CLI"
    }
    $pane.fields.access configure -text $info
    if {$::cyberMode} {
        set ::attach 0
        $pane.options.attach state disabled
        grid $pane.heading.leave
    } else {
        $pane.options.attach state !disabled
        grid remove $pane.heading.leave
    }
    if {$::cyberMode || $::provider == 4 || $lite} {
        set ::edit 0
        $pane.options.edit state disabled
    } else {
        $pane.options.edit state !disabled
    }
    scope
}

# Display the draft's scope without reading any of the selected text.
proc ::agentUI::scope {args} {
    variable pane
    if {![winfo exists $pane.context]} return
    if {$::cyberMode} {
        $pane.context configure -text "Cyber  ·  Sin adjuntos ni edición" -fg #6cdbb1
    } elseif {!$::attach} {
        $pane.context configure -text "Sin selección adjunta" -fg #9daec4
    } elseif {$::selectionInfo eq {}} {
        $pane.context configure -text "Selecciona texto en el editor" -fg #f4c279
    } else {
        $pane.context configure -text "Selección para adjuntar  ·  $::selectionInfo" -fg #6cdbb1
    }
}

proc ::agentUI::suggest {text} {
    variable task
    if {[string trim [agentTask]] ne ""} {$task insert end "\n"}
    $task insert end $text
    $task see end
    focusTask
}

proc ::agentUI::hint {} {
    variable pane
    variable task
    if {[$task compare end-1c == 1.0] && [focus] ne $task} {
        place $pane.composer.hint -in $task -x 0 -y 0 -relwidth 1
    } else {
        place forget $pane.composer.hint
    }
}

proc ::agentUI::scroll {bar first last} {
    if {$first <= 0 && $last >= 1} {
        if {[winfo manager $bar] ne ""} {grid remove $bar}
    } else {
        if {[winfo manager $bar] eq ""} {grid $bar}
        $bar set $first $last
    }
}

proc ::agentUI::fit {canvas pane} {
    set width [winfo width $canvas]
    set height [expr {max([winfo height $canvas], [winfo reqheight $pane])}]
    set bounds [list 0 0 $width $height]
    if {[$canvas cget -scrollregion] ne $bounds} {
        $canvas itemconfigure content -width $width -height $height
        $canvas configure -scrollregion $bounds
    }
}

# Keep focused controls visible when the inspector is shorter than its content.
proc ::agentUI::reveal {w} {
    variable pane
    set c [winfo parent $pane]
    set top [expr {[winfo rooty $w] - [winfo rooty $c]}]
    set overflow [expr {$top + [winfo height $w] - [winfo height $c]}]
    if {$top >= 0 && $overflow <= 0} {return}
    set offset [expr {$top < 0 ? $top - 8 : $overflow + 8}]
    $c yview moveto [expr {([$c canvasy 0] + $offset) / double([winfo height $pane])}]
}

proc ::agentUI::wheel {w step} {
    variable pane
    if {[winfo class $w] eq "Text"} {
        lassign [$w yview] first last
        if {($step < 0 && $first > 0) || ($step > 0 && $last < 1)} {return}
    }
    [winfo parent $pane] yview scroll $step units
    return -code break
}

proc ::agentUI::tagControls {w} {
    bindtags $w [linsert [bindtags $w] 0 BCAgentPanel]
    foreach child [winfo children $w] {::agentUI::tagControls $child}
}

proc ::agentUI::textArea {w bg height} {
    text $w.text -bg $bg -fg #e7edf6 -font bcUI -width 1 -height $height -wrap word \
        -bd 0 -highlightthickness 0 -padx 0 -pady 0 -insertbackground #e7edf6 \
        -selectbackground #354d68 -selectforeground white -exportselection 0 \
        -yscrollcommand [list ::agentUI::scroll $w.scroll]
    ttk::scrollbar $w.scroll -orient vertical -command [list $w.text yview]
    grid $w.text -row 0 -column 0 -sticky nsew
    grid $w.scroll -row 0 -column 1 -sticky ns
    grid columnconfigure $w 0 -weight 1
    grid rowconfigure $w 0 -weight 1
    bind $w.text <Tab> {focus [tk_focusNext %W]; break}
    bind $w.text <Shift-Tab> {focus [tk_focusPrev %W]; break}
    bind $w.text <Control-a> {%W tag add sel 1.0 end-1c; break}
    if {[tk windowingsystem] eq "x11"} {
        bind $w.text <ISO_Left_Tab> {focus [tk_focusPrev %W]; break}
    }
    return $w.text
}

proc agents {w} {
    set ::provider 4
    set ::model mrgreen/lite
    set ::program ""
    set ::attach 0
    set ::edit 0
    set ::cyberMode 0
    if {![info exists ::selectionInfo]} {set ::selectionInfo {}}
    set bg #161b25
    set text #e7edf6
    set muted #9daec4
    set line #2e3748
    set canvas #10141c
    frame $w -bg $bg -width 350 -height 580
    pack propagate $w 0
    frame $w.header -bg $bg -height 46
    pack propagate $w.header 0
    ::agentUI::spark $w.header.icon #ff667d $bg
    label $w.header.title -text Agentes -font bcBold -fg $text -bg $bg -padx 0
    actionButton $w.header.web "Chat web" {emit chat} ghost
    actionButton $w.header.mcp "MCP" {emit mcp} ghost
    pack $w.header.icon -side left -padx {16 9}
    pack $w.header.title -side left
    pack $w.header.web -side right -padx {0 10}
    pack $w.header.mcp -side right -padx {0 3}
    pack $w.header -side top -fill x

    # Keep a single fixed-width column. A compact window scrolls vertically
    # instead of clipping controls or compressing the task into one line.
    frame $w.body -bg $bg
    pack $w.body -fill both -expand 1
    set c $w.body.view
    canvas $c -bg $bg -bd 0 -highlightthickness 0 -width 1 -height 1 \
        -yscrollcommand [list ::agentUI::scroll $w.body.scroll]
    ttk::scrollbar $w.body.scroll -orient vertical -command [list $c yview]
    grid $c -row 0 -column 0 -sticky nsew
    grid $w.body.scroll -row 0 -column 1 -sticky ns
    grid columnconfigure $w.body 0 -weight 1
    grid rowconfigure $w.body 0 -weight 1
    set p $c.inner
    set ::agentUI::pane $p
    frame $p -bg $bg -padx 16 -pady 5
    $c create window 0 0 -window $p -anchor nw -tags content
    bind $c <Configure> [list ::agentUI::fit $c $p]
    bind $p <Configure> [list ::agentUI::fit $c $p]
    ::agentUI::cyberButton $p.cyber
    pack $p.cyber -fill x

    set f $p.fields
    frame $f -bg $bg
    label $f.source -text Proveedor -font bcSmall -fg $muted -bg $bg -padx 0
    label $f.target -text Modelo -font bcSmall -fg $muted -bg $bg -padx 0
    ttk::combobox $f.provider -values $::agentUI::names -width 1 -state readonly -font bcUI
    ttk::combobox $f.model -textvariable ::model -width 1 -font bcUI
    label $f.access -font bcSmall -fg $muted -bg $bg -padx 0
    actionButton $f.binary "Elegir ejecutable…" {emit choosecli} ghost
    grid $f.source -row 0 -column 0 -sticky w -padx {0 10}
    grid $f.provider -row 0 -column 1 -sticky ew
    grid $f.target -row 1 -column 0 -sticky w -pady {6 0}
    grid $f.model -row 1 -column 1 -sticky ew -pady {6 0}
    grid $f.binary -row 2 -column 0 -columnspan 2 -sticky ew -pady {3 0}
    grid $f.access -row 3 -column 0 -columnspan 2 -sticky w -pady {7 0}
    grid columnconfigure $f 1 -weight 1
    pack $f -fill x -pady {16 15}

    frame $p.heading -bg $bg
    label $p.heading.title -text Tarea -font bcBold -fg $text -bg $bg -padx 0
    actionButton $p.heading.leave "Salir de Cyber" {emit leave} ghost
    label $p.heading.keys -text "Ctrl+Intro" -font bcSmall -fg $muted -bg $bg -padx 0
    grid $p.heading.title -row 0 -column 0 -sticky w
    grid $p.heading.leave -row 0 -column 1 -sticky e -padx 8
    grid $p.heading.keys -row 0 -column 2 -sticky e
    grid columnconfigure $p.heading 0 -weight 1
    pack $p.heading -fill x -pady {0 7}
    set box $p.composer
    frame $box -bg $canvas -padx 10 -pady 9 -highlightthickness 1 -highlightbackground $line -highlightcolor #6cdbb1
    set t [::agentUI::textArea $box $canvas 4]
    set ::agentUI::task $t
    $t configure -undo 1 -maxundo 24 -spacing2 2 -spacing3 2
    bind $t <Control-z> {catch {%W edit undo}; break}
    bind $t <Control-y> {catch {%W edit redo}; break}
    label $box.hint -bg $canvas -fg $muted -font bcUI -anchor w -padx 0 -pady 0 \
        -text "Escribe una tarea para el agente…"
    bind $box.hint <Button-1> {focusTask}
    bind $t <FocusIn> ::agentUI::hint
    bind $t <FocusOut> ::agentUI::hint
    bind $t <<Modified>> {if {[%W edit modified]} {::agentUI::hint; %W edit modified 0}}
    bind $t <Control-Return> {emit send; break}
    frame $box.chips -bg $canvas
    foreach {id title suggestion} {
        explain Explicar {Explica este código paso a paso.}
        review Revisar {Revisa el código. Prioriza posibles errores y su impacto.}
        tests Pruebas {Propón pruebas para los casos límite.}
    } {
        actionButton $box.chips.$id $title [list ::agentUI::suggest $suggestion]
        pack $box.chips.$id -side left -fill x -expand 1 -padx 2
    }
    grid $box.chips -row 1 -column 0 -columnspan 2 -sticky ew -pady {8 0}
    pack $box -fill x

    frame $p.options -bg $bg
    ttk::checkbutton $p.options.attach -text "Adjuntar selección" -variable ::attach -style Agent.TCheckbutton
    ttk::checkbutton $p.options.edit -text "Permitir edición" -variable ::edit -style Agent.TCheckbutton
    pack $p.options.attach -side left
    pack $p.options.edit -side right
    pack $p.options -fill x -pady {10 4}
    label $p.context -font bcSmall -bg $bg -anchor w -padx 0
    pack $p.context -fill x -pady {0 11}
    frame $p.go -bg $bg
    actionButton $p.go.send "Revisar y enviar" {emit send} primary
    actionButton $p.go.stop "Detener" {emit stop}
    $p.go.stop configure -fg #ff8295 -activeforeground #ff8295
    grid $p.go.send -row 0 -column 0 -sticky ew
    grid $p.go.stop -row 0 -column 0 -sticky ew
    grid columnconfigure $p.go 0 -weight 1
    pack $p.go -fill x

    frame $p.rule -height 1 -bg $line
    pack $p.rule -fill x -pady {18 9}
    frame $p.result -bg $bg
    label $p.result.title -text Respuesta -font bcBold -fg $text -bg $bg -padx 0
    actionButton $p.result.review "Revisión local" {emit review} ghost
    pack $p.result.title -side left
    pack $p.result.review -side right
    pack $p.result -fill x
    frame $p.answer -bg $canvas -padx 10 -pady 9 -highlightthickness 1 -highlightbackground $line -highlightcolor #6cdbb1
    set ::agentUI::output [::agentUI::textArea $p.answer $canvas 4]
    $::agentUI::output configure -spacing2 3 -spacing3 2 -state disabled
    frame $p.answer.hint -bg $canvas
    ::agentUI::spark $p.answer.hint.icon $muted $canvas
    label $p.answer.hint.text -bg $canvas -fg $muted -font bcSmall
    pack $p.answer.hint.icon -pady {0 6}
    pack $p.answer.hint.text
    pack $p.answer -fill both -expand 1 -pady {6 7}

    $f.provider current 4
    bind $f.provider <<ComboboxSelected>> ::agentUI::providerChanged
    # Showing or hiding the CLI picker / Cyber action changes the required
    # height without necessarily resizing the outer canvas.
    bind $f <Configure> [list ::agentUI::fit $c $p]
    bind $p.heading <Configure> [list ::agentUI::fit $c $p]
    bind BCAgentPanel <FocusIn> {::agentUI::reveal %W}
    bind BCAgentPanel <MouseWheel> {::agentUI::wheel %W [expr {%D > 0 ? -1 : 1}]}
    bind BCAgentPanel <Button-4> {::agentUI::wheel %W -1}
    bind BCAgentPanel <Button-5> {::agentUI::wheel %W 1}
    ::agentUI::tagControls $p
    trace add variable ::selectionInfo write ::agentUI::scope
    trace add variable ::attach write ::agentUI::scope
    trace add variable ::model write ::agentUI::permissions
    trace add variable ::cyberMode write ::agentUI::permissions
    bind $w <Destroy> {
        trace remove variable ::selectionInfo write ::agentUI::scope
        trace remove variable ::attach write ::agentUI::scope
        trace remove variable ::model write ::agentUI::permissions
        trace remove variable ::cyberMode write ::agentUI::permissions
    }
    ::agentUI::providerChanged
    ::agentUI::hint
    agentBusy 0
    agentAnswer ""
    return $w
}

proc focusTask {} {focus $::agentUI::task}
proc agentTask {} {return [$::agentUI::task get 1.0 end-1c]}

proc agentDraft {text cyberMode} {
    set t $::agentUI::task
    $t delete 1.0 end
    $t insert 1.0 $text
    $t edit reset
    $t mark set insert 1.0
    $t see 1.0
    set ::attach 0
    set ::edit 0
    set ::cyberMode $cyberMode
    ::agentUI::hint
    focusTask
}

proc agentBinary {path} {
    set ::program $path
    dict set ::agentUI::programs $::provider $path
    set caption "Elegir ejecutable…"
    if {$path ne ""} {
        set name [file tail $path]
        if {[string length $name] > 24} {set name "[string range $name 0 22]…"}
        set caption "Cambiar · $name"
    }
    $::agentUI::pane.fields.binary configure -text $caption
}

proc agentAnswer {text} {
    set t $::agentUI::output
    $t configure -state normal
    $t delete 1.0 end
    $t insert 1.0 $text
    $t see 1.0
    $t configure -state disabled
    set hint $::agentUI::pane.answer.hint
    if {$text eq ""} {
        $hint.text configure -text [expr {$::agentUI::busy ? "Esperando al agente…" : "Aquí aparecerá la respuesta"}]
        place $hint -relx 0.5 -rely 0.5 -anchor center
    } else {
        place forget $hint
    }
}

proc agentBusy {busy} {
    set ::agentUI::busy $busy
    set p $::agentUI::pane
    if {$busy} {
        grid remove $p.go.send
        grid $p.go.stop
        agentAnswer ""
    } else {
        grid remove $p.go.stop
        grid $p.go.send
    }
}
