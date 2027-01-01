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
    font create bcSmall -family $face -size -11
    font create bcBold -family $face -size -13 -weight bold
    font create bcMono -family $mono -size -15
    font create bcTitle -family $face -size -32 -weight bold
    option add *Font bcUI
    option add *Text.inactiveSelectBackground #33455e
    option add *Text.selectBorderWidth 0
    option add *Text.highlightColor #6cdbb1
    option add *Listbox.background #20242d
    option add *Listbox.foreground #e7eaf0
    option add *Listbox.selectBackground #37445a
    option add *Listbox.selectForeground white
    ttk::style theme use clam
    ttk::style configure . -background #17191f -foreground #e7eaf0 -font bcUI \
        -bordercolor #303540 -darkcolor #242935 -lightcolor #242935 -focuscolor #6cdbb1
    ttk::style configure TScrollbar -background #363d4b -troughcolor #15181d -arrowsize 11 \
        -bordercolor #15181d -arrowcolor #8892a3 -lightcolor #363d4b -darkcolor #363d4b
    ttk::style map TScrollbar -background {active #536177 pressed #536177}
    ttk::style configure TCombobox -fieldbackground #111318 -background #222630 \
        -arrowcolor #c5ccd7 -padding 5 -insertcolor white -arrowsize 13
    ttk::style map TCombobox -fieldbackground {readonly #111318} -foreground {readonly #e7eaf0} \
        -bordercolor {focus #6cdbb1} -selectbackground {readonly #111318} -selectforeground {readonly #e7eaf0} \
        -background {active #303644 readonly #222630}
    ttk::style configure TCheckbutton -indicatorbackground #111318 -indicatormargin {1 2 6 2}
    ttk::style map TCheckbutton -background {active #17191f} -indicatorbackground {selected #6cdbb1 !selected #111318} \
        -foreground {disabled #828c9e}
}
proc actionButton {w text command {kind normal}} {
    set font bcUI
    set pad 5
    switch $kind {
        primary {set bg #6cdbb1; set fg #102b25; set hover #89ecc6; set font bcBold; set pad 8}
        ghost   {set bg #17191f; set fg #b4bfd0; set hover #2b303a}
        default {set bg #262b35; set fg #dde3ed; set hover #353d4c}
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
        -smooth 1 -fill #f0516b
    foreach x {26 38} d {-8 8} {
        $w create line $x 29 [expr {$x+$d}] 37 $x 45 -width [expr {max(1.6,$size/17.0)}] \
            -fill white -joinstyle round -capstyle round
    }
    $w scale all 0 0 [expr {$size/64.0}] [expr {$size/64.0}]
    return $w
}
proc side {name mode} {
    if {[winfo manager .work] eq ""} {return}
    set w .work.$name
    set visible [expr {$w in [.work panes]}]
    if {$mode eq "toggle" && $visible} {
        set ::width($name) [winfo width $w]
        .work forget $w
        focusEditor
        return
    }
    if {!$visible} {
        set pos [expr {$name eq "files" ? "-before" : "-after"}]
        set minimum [expr {$name eq "files" ? 165 : 315}]
        .work add $w $pos .work.code -minsize $minimum -width $::width($name) -stretch never
    }
    if {$name eq "files"} {focusFiles} else {focusTask}
}
proc menuGroup {name label items} {
    set w .head.$name
    menubutton $w -text $label -bg #17191f -fg #bec6d4 -activebackground #292e38 \
        -activeforeground white -bd 0 -padx 9 -pady 6 -menu $w.menu -cursor hand2
    pack $w -side left
    menu $w.menu -tearoff 0 -background #20242d -foreground #e7eaf0 -activebackground #334358 \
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
    frame .head -height 46 -bg #17191f
    pack propagate .head 0
    pack [logo .head.icon 23 #17191f] -side left -padx {14 4}
    label .head.name -text BloodCode -bg #17191f -fg #f1f3f8 -font bcBold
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
        canvas $c -width 26 -height 26 -bd 0 -bg #17191f -highlightthickness 0 -cursor hand2
        $c create rectangle 4 6 22 20 -outline #acb5c4 -width 1.5
        $c create line $x 6 $x 20 -fill #acb5c4 -width 1.5
        bind $c <Button-1> [list side $name toggle]
        bind $c <Enter> {%W configure -background #2b303a}
        bind $c <Leave> {%W configure -background #17191f}
        pack $c -side right -padx 6
    }
    actionButton .head.save Guardar {emit save}
    pack .head.save -side right -padx 10
    actionButton .head.project "Abrir proyecto" {emit project} ghost
    pack .head.project -expand 1 -padx 12
}
proc initWindow {version} {
    wm withdraw .
    theme
    wm title . BloodCode
    wm protocol . WM_DELETE_WINDOW {emit quit}
    . configure -bg #2b303a
    set width [expr {min(1360,[winfo screenwidth .]-42)}]
    set height [expr {min(840,[winfo screenheight .]-90)}]
    wm minsize . 760 505
    wm geometry . "${width}x${height}"
    set ::position {}
    set ::status "Listo"
    header
    panedwindow .work -bg #2b303a -bd 0 -relief flat -sashwidth 3 -sashrelief flat -opaqueresize 1
    explorer .work.files
    editor .work.code
    agents .work.agents
    set ::width(files) 224
    set ::width(agents) 354
    .work add .work.files -width 224 -minsize 165 -stretch never
    .work add .work.code -minsize 260 -stretch always
    .work add .work.agents -width 354 -minsize 315 -stretch never
    frame .foot -bg #17191f -padx 12 -pady 4
    label .foot.version -text "BloodCode   $version" -font bcSmall -fg #97a3b7 -bg #17191f
    label .foot.pos -textvariable ::position -font bcSmall -fg #ccd4e0 -bg #17191f
    label .foot.utf -text "UTF-8" -font bcSmall -fg #97a3b7 -bg #17191f
    pack .foot.version .foot.utf .foot.pos -side right -padx 10
    label .foot.dot -text "●" -font bcSmall -fg #6cdbb1 -bg #17191f
    label .foot.info -textvariable ::status -anchor w -font bcSmall -fg #ccd4e0 -bg #17191f
    pack .foot.dot .foot.info -side left -padx 3
    frame .home -bg #111318
    frame .home.card -bg #111318
    set c .home.card
    pack [logo $c.logo 72 #111318]
    label $c.title -text BloodCode -font bcTitle -bg #111318 -fg #f3f4fa
    label $c.sub -text "Editor de código y agentes de MrGreen" -font bcUI -bg #111318 -fg #a0aaba
    pack $c.title -pady {14 0}
    pack $c.sub -pady {4 32}
    actionButton $c.open "   Abrir proyecto     Ctrl + Mayús + O   " {emit project} primary
    pack $c.open -ipady 3
    actionButton $c.mcp "Configurar MrGreen Cyber por MCP" {emit mcp} ghost
    pack $c.mcp -pady 10
    label $c.ver -text "v$version" -font bcSmall -bg #111318 -fg #939daf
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
    .head.project configure -text $short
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
    toplevel .dialog -bg #17191f -padx 22 -pady 20
    wm withdraw .dialog
    wm transient .dialog .
    wm title .dialog $title
    label .dialog.title -text $title -font bcBold -bg #17191f -fg #e7eaf0
    label .dialog.note -text $description -font bcUI -wraplength 530 -justify left -bg #17191f -fg #b2bdd0
    pack .dialog.title .dialog.note -anchor w -pady {0 12}
    frame .dialog.controls -bg #17191f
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
    entry .dialog.input -bg #111318 -fg #e7eaf0 -insertbackground white -bd 0 -width 48 \
        -exportselection 0 -show $mask -highlightthickness 1 -highlightcolor #6cdbb1 -highlightbackground #303540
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
    frame .dialog.preview -bg #111318
    text .dialog.preview.text -font bcUI -width 66 -height 12 -bg #111318 -fg #e7eaf0 \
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
