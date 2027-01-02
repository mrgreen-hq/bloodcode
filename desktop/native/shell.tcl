# One Tk event loop. Only wake the host for a command or an active child.
set ::pending {}
set ::wake 0
proc emit {action {value {}}} {
    lappend ::pending "$action\t$value"
    incr ::wake
}
proc nextEvent {busy} {
    if {![llength $::pending]} {
        if {$busy} {set timer [after 45 {incr ::wake}]}
        vwait ::wake
        if {$busy} {after cancel $timer}
    }
    if {![llength $::pending]} {return tick}
    set event [lindex $::pending 0]
    set ::pending [lrange $::pending 1 end]
    return $event
}
proc returnOk {} {return ok}
proc bgerror {error} {
    set ::status "No se pudo completar la acción en la ventana."
    puts stderr {BloodCode: error de interfaz}
}
proc theme {} {
    set windows [expr {[tk windowingsystem] eq "win32"}]
    set face [expr {$windows ? "Segoe UI" : "DejaVu Sans"}]
    set mono [expr {$windows ? "Consolas" : "DejaVu Sans Mono"}]
    font create bcUI -family $face -size -13
    font create bcSmall -family $face -size -12
    font create bcBold -family $face -size -13 -weight bold
    font create bcMono -family $mono -size -15
    font create bcTitle -family $face -size -32 -weight bold
    option add *Font bcUI
    option add *Text.inactiveSelectBackground #354d68
    option add *Text.selectBorderWidth 0
    option add *Text.highlightColor #6cdbb1
    option add *Listbox.background #222a38
    option add *Listbox.foreground #e7edf6
    option add *Listbox.selectBackground #354d68
    option add *Listbox.selectForeground white
    ttk::style theme use clam
    ttk::style configure . -background #161b25 -foreground #e7edf6 -font bcUI \
        -bordercolor #354154 -darkcolor #222a38 -lightcolor #222a38 -focuscolor #6cdbb1
    ttk::style configure TButton -background #222a38 -padding {5 4} -relief flat
    ttk::style configure Compact.TButton -font bcSmall -padding {2 4}
    ttk::style map TButton -background {pressed #354d68 active #334358} -foreground {active white} \
        -bordercolor {focus #6cdbb1} -lightcolor {active #334358} -darkcolor {active #334358}
    ttk::style configure TScrollbar -background #363d4b -troughcolor #10141c -arrowsize 11 \
        -bordercolor #10141c -arrowcolor #8892a3 -lightcolor #363d4b -darkcolor #363d4b
    ttk::style map TScrollbar -background {active #536177 pressed #536177}
    ttk::style configure TCombobox -fieldbackground #10141c -background #222a38 \
        -arrowcolor #c5ccd7 -padding 5 -insertcolor white -arrowsize 13
    ttk::style map TCombobox -fieldbackground {readonly #10141c} -foreground {readonly #e7edf6} \
        -bordercolor {focus #6cdbb1} -selectbackground {readonly #10141c} -selectforeground {readonly #e7edf6} \
        -background {active #334358 readonly #222a38}
    ttk::style configure Agent.TCheckbutton -font bcSmall
    ttk::style configure TCheckbutton -indicatorbackground #10141c -indicatormargin {1 2 6 2}
    ttk::style map TCheckbutton -background {active #161b25} -indicatorbackground {selected #6cdbb1 !selected #10141c} \
        -foreground {disabled #828c9e}
}
proc actionButton {w text command {kind normal}} {
    set font bcUI
    set pad 5
    switch $kind {
        primary {set bg #6cdbb1; set fg #102b25; set hover #89ecc6; set font bcBold; set pad 8}
        ghost   {set bg #161b25; set fg #b4bfd0; set hover #2e3748}
        default {set bg #222a38; set fg #dde3ed; set hover #353d4c}
    }
    button $w -text $text -command $command -font $font -background $bg -foreground $fg \
        -activebackground $hover -activeforeground $fg -disabledforeground #767e8d \
        -relief flat -overrelief flat -padx 9 -pady $pad -bd 0 -cursor hand2 \
        -highlightcolor #6cdbb1 -highlightbackground $bg -highlightthickness 1 -takefocus 1
    bind $w <Return> {%W invoke; break}
    return $w
}
proc logo {w size bg} {
    canvas $w -height $size -width $size -bd 0 -highlightthickness 0 -bg $bg
    $w create polygon 32 1 32 1 57 30 57 46 47 58 32 63 17 58 7 46 7 30 \
        -smooth 1 -fill #ff667d
    foreach x {26 38} d {-8 8} {
        $w create line $x 29 [expr {$x+$d}] 37 $x 45 -width [expr {max(1.6,$size/17.0)}] \
            -fill white -joinstyle round -capstyle round
    }
    $w scale all 0 0 [expr {$size/64.0}] [expr {$size/64.0}]
    return $w
}
proc panelState {name} {
    set color [expr {".work.$name" in [.work panes] ? "#6cdbb1" : ""}]
    .head.$name itemconfigure indicator -fill $color
}
proc side {name mode} {
    if {[winfo manager .work] eq ""} {return}
    set w .work.$name
    set visible [expr {$w in [.work panes]}]
    if {$mode eq "toggle" && $visible} {
        set ::width($name) [winfo width $w]
        .work forget $w
        panelState $name
        focusEditor
        return
    }
    if {!$visible} {
        set pos [expr {$name eq "files" ? "-before" : "-after"}]
        set minimum [expr {$name eq "files" ? 165 : 315}]
        .work add $w $pos .work.code -minsize $minimum -width $::width($name) -stretch never
        panelState $name
    }
    if {$name eq "files"} {focusFiles} else {focusTask}
}
proc menuGroup {name label items} {
    set w .head.$name
    menubutton $w -text $label -bg #161b25 -fg #bec6d4 -activebackground #222a38 \
        -activeforeground white -bd 0 -padx 9 -pady 6 -menu $w.menu -cursor hand2
    pack $w -side left
    menu $w.menu -tearoff 0 -background #222a38 -foreground #e7edf6 -activebackground #334358 \
        -activeforeground white -bd 1 -relief flat
    foreach {title key event cmd} $items {
        $w.menu add command -label $title -accelerator $key -command $cmd
        if {$event ne ""} {bind . <$event> "[list shortcut $cmd]; break"}
    }
}
proc shortcut {command} {
    if {[winfo manager .home] ne "" && $command ni {{emit project} {emit quit} {emit mcp} {emit chat}}} {
        emit project
        return
    }
    uplevel #0 $command
}
proc header {} {
    frame .head -height 46 -bg #161b25
    pack propagate .head 0
    pack [logo .head.icon 23 #161b25] -side left -padx {14 4}
    label .head.name -text BloodCode -bg #161b25 -fg #f1f3f8 -font bcBold
    pack .head.name -side left -padx {0 17}
    menuGroup file Archivo {
        {Abrir proyecto…} Ctrl+Mayús+O Control-Shift-O {emit project}
        {Nuevo archivo…} Ctrl+N Control-n {emit new}
        Guardar Ctrl+S Control-s {emit save}
        {Guardar copia…} Ctrl+Mayús+S Control-Shift-S {emit copy}
        {Recargar desde disco} {} {} {emit reload}
        {Cerrar pestaña} Ctrl+W Control-w {emit close}
        Salir Ctrl+Mayús+W Control-Shift-W {emit quit}
    }
    menuGroup edit Editar {
        Deshacer Ctrl+Z Control-z docUndo
        Rehacer Ctrl+Y Control-y docRedo
        {Buscar y reemplazar} Ctrl+F Control-f docFind
        Siguiente F3 F3 docNext
        Anterior Mayús+F3 Shift-F3 {docNext 1}
        {Ir a línea} Ctrl+G Control-g docGoto
    }
    menuGroup view Ver {
        {Buscar archivo} Ctrl+P Control-p {side files show}
        Explorador Ctrl+B Control-b {side files toggle}
        {Panel de agentes} Ctrl+J Control-j {side agents toggle}
        {Actualizar proyecto} F5 F5 {emit refresh}
    }
    menuGroup agent Agentes {
        {Escribir tarea} Ctrl+L Control-l {side agents show}
        {MrGreen Cyber} Ctrl+Alt+U Control-Alt-u {emit cyber}
        {Configurar MCP} {} {} {emit mcp}
        {Revisión local} Ctrl+Mayús+U Control-Shift-U {emit review}
        {Revisar y enviar} Ctrl+Intro Control-Return {emit send}
        Detener Ctrl+Mayús+. Control-Shift-greater {emit stop}
        {Chat web} Ctrl+Mayús+I Control-Shift-I {emit chat}
    }
    foreach {name x} {agents 17 files 9} {
        set c .head.$name
        canvas $c -width 26 -height 26 -bd 0 -bg #161b25 -cursor hand2 -takefocus 1 \
            -highlightthickness 1 -highlightbackground #161b25 -highlightcolor #6cdbb1
        set left [expr {$name eq "files" ? 4 : $x}]
        $c create rectangle $left 6 [expr {$left+5}] 20 -outline {} -tags indicator
        $c create rectangle 4 6 22 20 -outline #b4bfd0 -width 1.5
        $c create line $x 6 $x 20 -fill #b4bfd0 -width 1.5
        foreach event {<Button-1> <Return> <space>} {bind $c $event "[list side $name toggle]; break"}
        bind $c <Enter> {%W configure -background #2e3748}
        bind $c <Leave> {%W configure -background #161b25}
        pack $c -side right -padx 6
    }
    actionButton .head.save Guardar {emit save}
    pack .head.save -side right -padx 10
    actionButton .head.project "Abrir proyecto" {emit project}
    set folder [image create photo -width 19 -height 16]
    $folder put #8fabc8 -to 0 2 7 6
    $folder put #8fabc8 -to 0 4 16 14
    $folder put #bdd9f3 -to 0 6 16 14
    .head.project configure -image $folder -compound left -padx 12
    pack .head.project -expand 1 -padx 12
}
proc initWindow {version} {
    wm withdraw .
    theme
    wm title . BloodCode
    wm protocol . WM_DELETE_WINDOW {emit quit}
    . configure -bg #2e3748
    set width [expr {min(1360,[winfo screenwidth .]-42)}]
    set height [expr {min(840,[winfo screenheight .]-90)}]
    wm minsize . 760 505
    wm geometry . "${width}x${height}"
    set ::position {}
    set ::selectionInfo {}
    set ::status "Listo"
    header
    panedwindow .work -bg #2e3748 -bd 0 -relief flat -sashwidth 3 -sashrelief flat -opaqueresize 1
    explorer .work.files
    editor .work.code
    agents .work.agents
    set ::width(files) 224
    set ::width(agents) 354
    .work add .work.files -width 224 -minsize 165 -stretch never
    .work add .work.code -minsize 260 -stretch always
    .work add .work.agents -width 354 -minsize 315 -stretch never
    panelState files
    panelState agents
    frame .foot -bg #161b25 -padx 12 -pady 4
    label .foot.version -text "BloodCode   $version" -font bcSmall -fg #9daec4 -bg #161b25
    label .foot.pos -textvariable ::position -font bcSmall -fg #ccd4e0 -bg #161b25
    .foot.pos configure -cursor hand2
    bind .foot.pos <Button-1> {docGoto}
    bind .foot.pos <Enter> {%W configure -fg #6cdbb1}
    bind .foot.pos <Leave> {%W configure -fg #ccd4e0}
    label .foot.selection -textvariable ::selectionInfo -font bcSmall -fg #6cdbb1 -bg #161b25
    label .foot.utf -text "UTF-8" -font bcSmall -fg #9daec4 -bg #161b25
    pack .foot.version .foot.utf .foot.pos .foot.selection -side right -padx 8
    label .foot.dot -text "●" -font bcSmall -fg #6cdbb1 -bg #161b25
    label .foot.info -textvariable ::status -anchor w -font bcSmall -fg #ccd4e0 -bg #161b25
    pack .foot.dot .foot.info -side left -padx 3
    frame .home -bg #10141c
    frame .home.card -bg #10141c
    set c .home.card
    pack [logo $c.logo 72 #10141c]
    label $c.title -text BloodCode -font bcTitle -bg #10141c -fg #f3f4fa
    label $c.sub -text "Editor de código y agentes de MrGreen" -font bcUI -bg #10141c -fg #9daec4
    pack $c.title -pady {14 0}
    pack $c.sub -pady {4 32}
    actionButton $c.open "   Abrir proyecto     Ctrl + Mayús + O   " {emit project} primary
    pack $c.open -ipady 3
    actionButton $c.mcp "Configurar MrGreen Cyber por MCP" {emit mcp} ghost
    pack $c.mcp -pady 10
    label $c.ver -text "v$version" -font bcSmall -bg #10141c -fg #9daec4
    pack $c.ver -pady {22 0}
    place $c -relx .5 -rely .46 -anchor center
    pack .home -fill both -expand 1
    focus $c.open
    wm deiconify .
    return ok
}
proc projectTitle {path} {
    set short [file tail $path]
    if {$short eq ""} {set short $path}
    wm title . "$short  —  BloodCode"
    if {[string length $short]>30} {set short "[string range $short 0 28]…"}
    .head.project configure -text " $short"
    pack forget .home
    pack .head -side top -fill x -pady {0 1}
    pack .foot -side bottom -fill x -pady {1 0}
    pack .work -fill both -expand 1
    set ::bcFiles::query {}
    agentDraft {} 0
    agentAnswer {}
    focusFiles
}
proc treeData {raw current count partial} {
    set rows {}
    foreach line [split [string trimright $raw \n] \n] {lappend rows [split $line \t]}
    showExplorer $rows $current $count $partial
}
proc chooseProject {} {tk_chooseDirectory -title "Abrir proyecto" -mustexist 1}
proc chooseBinary {} {
    set path [tk_getOpenFile -title "Elige un ejecutable de confianza"]
    if {$path ne ""} {agentBinary $path}
}
proc notice {msg} {tk_messageBox -title BloodCode -message $msg -icon info}
proc confirmClose {path} {
    tk_messageBox -title BloodCode -type yesnocancel -default cancel -icon question \
        -message "¿Guardar los cambios de $path antes de cerrar?"
}
proc confirmReload {} {
    tk_messageBox -title BloodCode -type yesno -default no -icon question \
        -message "¿Descartar los cambios locales y recargar el archivo?"
}
proc confirmReplace {} {
    tk_messageBox -title BloodCode -type yesno -default no -icon question \
        -message "¿Reemplazar la tarea actual por el borrador de Cyber?"
}
proc reviewDialog {info} {
    tk_messageBox -title "Revisión local" -type yesno -default no -icon question \
        -message "$info\n\nLa revisión local terminó. ¿Añadir indicaciones para que el agente justifique los hallazgos?"
}
proc appendReview {} {
    agentDraft "[agentTask]\n\nDistingue hechos de hipótesis. Indica la evidencia y las limitaciones, y propone cómo comprobar cada corrección." $::cyberMode
}
proc modal {title description} {
    toplevel .dialog -bg #161b25 -padx 22 -pady 20
    wm withdraw .dialog
    wm transient .dialog .
    wm title .dialog $title
    label .dialog.title -text $title -font bcBold -bg #161b25 -fg #e7edf6
    label .dialog.note -text $description -font bcUI -wraplength 530 -justify left -bg #161b25 -fg #b2bdd0
    pack .dialog.title .dialog.note -anchor w -pady {0 12}
    frame .dialog.controls -bg #161b25
    actionButton .dialog.controls.cancel Cancelar {destroy .dialog} ghost
    actionButton .dialog.controls.ok Aceptar {set ::confirmed 1; destroy .dialog} primary
    pack .dialog.controls.ok .dialog.controls.cancel -side right -padx 4
    pack .dialog.controls -side bottom -fill x -pady {16 0}
    set ::confirmed 0
    bind .dialog <Escape> {destroy .dialog}
}
proc waitModal {first} {
    update idletasks
    set x [expr {max(0,[winfo rootx .]+([winfo width .]-[winfo reqwidth .dialog])/2)}]
    set y [expr {max(0,[winfo rooty .]+([winfo height .]-[winfo reqheight .dialog])/2)}]
    wm geometry .dialog +$x+$y
    wm deiconify .dialog
    tkwait visibility .dialog
    grab set .dialog
    focus $first
    tkwait window .dialog
}
proc askValue {title note mask} {
    modal $title $note
    entry .dialog.input -bg #10141c -fg #e7edf6 -insertbackground white -bd 0 -width 48 \
        -exportselection 0 -show $mask -highlightthickness 1 -highlightcolor #6cdbb1 -highlightbackground #354154
    pack .dialog.input -fill x -ipady 8
    .dialog.controls.ok configure -command {set ::answer [.dialog.input get]; destroy .dialog}
    bind .dialog.input <Return> {.dialog.controls.ok invoke; break}
    set ::answer {}
    waitModal .dialog.input
    set value $::answer
    unset ::answer
    return $value
}
proc askKey {} {askValue "Clave de MrGreen" "Se usará para esta tarea. No se guarda en el editor." *}
proc askName {title} {askValue $title "Ruta relativa al proyecto. Usa una carpeta existente." {}}
proc confirmSend {info prompt} {
    modal "Revisar envío" $info
    .dialog.controls.ok configure -text "Enviar tarea"
    frame .dialog.preview -bg #10141c
    text .dialog.preview.text -font bcUI -width 66 -height 12 -bg #10141c -fg #e7edf6 \
        -highlightthickness 0 -bd 0 -padx 12 -pady 10 -wrap word -yscrollcommand {.dialog.preview.bar set}
    ttk::scrollbar .dialog.preview.bar -command {.dialog.preview.text yview}
    pack .dialog.preview.bar -side right -fill y
    pack .dialog.preview.text -fill both -expand 1
    pack .dialog.preview -fill both -expand 1
    .dialog.preview.text insert 1.0 $prompt
    .dialog.preview.text configure -state disabled
    waitModal .dialog.controls.cancel
    if {$::confirmed} {return yes}
    return no
}
proc showChat {} {
    if {[tk windowingsystem] eq "win32"} {
        set launcher [file join $::env(SystemRoot) explorer.exe]
    } else {set launcher /usr/bin/xdg-open}
    if {[catch {exec $launcher https://chat.mrgreen.sh/ &}]} {notice "Abre https://chat.mrgreen.sh/ en tu navegador."}
}
