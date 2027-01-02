# The Blood host validates the case and constructs the draft. No raw alerts
# leave the editor through this view, and no text is evaluated as Tcl.
namespace eval ::cyberUI {
    variable skills {triage timeline remediation}
    variable platforms {wazuh elastic sentinel}
    variable pending {}
    variable ready {}
}

proc ::cyberUI::panel {w title owner} {
    toplevel $w -bg #161b25 -padx 22 -pady 18
    wm withdraw $w
    wm title $w $title
    wm transient $w $owner
    grid columnconfigure $w 0 -weight 1
    frame $w.header -bg #161b25
    canvas $w.header.shield -bg #161b25 -bd 0 -highlightthickness 0 -width 26 -height 27
    $w.header.shield create line 13 2 23 5 22 14 18 21 13 25 8 21 4 14 3 5 13 2 \
        -width 2 -fill #6cdbb1 -joinstyle round
    $w.header.shield create line 8 13 12 17 18 9 -fill #6cdbb1 -width 2 -capstyle round
    label $w.header.title -text $title -font bcBold -fg #e7edf6 -bg #161b25
    pack $w.header.shield -side left -padx {0 9}
    pack $w.header.title -side left
    grid $w.header -row 0 -column 0 -sticky ew
    frame $w.footer -bg #161b25
    bind $w <Escape> [list destroy $w]
}

proc ::cyberUI::present {w owner first} {
    update idletasks
    set width [expr {max(620, [winfo reqwidth $w])}]
    set height [expr {min([winfo reqheight $w], [winfo screenheight $w] - 85)}]
    set x [expr {max(0, [winfo rootx $owner] + ([winfo width $owner] - $width) / 2)}]
    set y [expr {max(0, [winfo rooty $owner] + ([winfo height $owner] - $height) / 2)}]
    wm minsize $w 570 390
    wm geometry $w "${width}x${height}+$x+$y"
    wm deiconify $w
    raise $w
    grab set $w
    focus $first
}

proc ::cyberUI::note {w text} {
    label $w -text $text -font bcSmall -bg #161b25 -fg #a9b1c2 -anchor w \
        -justify left -wraplength 520 -padx 0 -pady 0
}

proc ::cyberUI::textBox {w rows font} {
    frame $w -bg #10141c -highlightthickness 1 -highlightbackground #2e3748
    text $w.text -bg #10141c -fg #e7edf6 -selectbackground #354d68 -selectforeground white \
        -font $font -bd 0 -highlightthickness 0 -padx 11 -pady 10 -width 1 -height $rows \
        -wrap word -state disabled -exportselection 0 -yscrollcommand [list $w.bar set]
    ttk::scrollbar $w.bar -orient vertical -command [list $w.text yview]
    pack $w.bar -side right -fill y
    pack $w.text -fill both -expand 1
}

proc ::cyberUI::show {w text} {
    $w configure -state normal
    $w delete 1.0 end
    $w insert 1.0 $text
    $w see 1.0
    $w configure -state disabled
}

proc ::cyberUI::options {} {
    return [list $::skill $::platform $::caseId $::useAlerts]
}

proc ::cyberUI::changed {args} {
    variable ready
    if {![winfo exists .cyber.box]} {return}
    if {$ready ne {}} {::cyberUI::show .cyber.box.text ""}
    set ready {}
    .cyber.footer.use configure -state disabled
    .cyber.status configure -text "Revisa la vista previa antes de usar el borrador." -fg #9daec4
}

proc ::cyberUI::request {} {
    variable pending
    if {$pending ne {}} {return}
    ::cyberUI::changed
    set pending [::cyberUI::options]
    .cyber.footer.preview configure -state disabled
    .cyber.status configure -text "Preparando el borrador…"
    emit preview
}

proc ::cyberUI::accept {} {
    variable ready
    if {$ready ne {} && $ready eq [::cyberUI::options]} {emit accept}
}

proc ::cyberUI::dispose {w} {
    if {$w ne ".cyber"} {return}
    foreach name {skill platform caseId useAlerts} {
        trace remove variable ::$name write ::cyberUI::changed
    }
    set ::cyberUI::pending {}
    set ::cyberUI::ready {}
    set ::caseId ""
}

proc cyberDialog {} {
    if {[winfo exists .cyber]} {raise .cyber; return}
    set ::skill triage
    set ::platform wazuh
    set ::caseId ""
    set ::useAlerts 0
    ::cyberUI::panel .cyber "MrGreen Cyber" .
    bind .cyber <Destroy> {::cyberUI::dispose %W}
    actionButton .cyber.header.mcp "Conectar por MCP" {emit mcp} ghost
    pack .cyber.header.mcp -side right
    ::cyberUI::note .cyber.intro "Prepara una tarea defensiva en tu equipo. Elige una guía sin datos o resume una selección de alertas."
    grid .cyber.intro -row 1 -column 0 -sticky ew -pady {10 16}

    set f .cyber.fields
    frame $f -bg #161b25
    foreach {title name col} {{Tarea defensiva} skill 0 Plataforma platform 1 {Caso opcional} case 2} {
        ::cyberUI::note $f.$name$col $title
        grid $f.$name$col -row 0 -column $col -sticky ew -pady {0 5}
        grid columnconfigure $f $col -weight 1 -uniform choices
    }
    ttk::combobox $f.skill -state readonly -font bcUI -width 1 -values {Triaje Cronología Remediación}
    ttk::combobox $f.platform -state readonly -font bcUI -width 1 \
        -values {Wazuh {Elastic Security} {Microsoft Sentinel}}
    $f.skill current 0
    $f.platform current 0
    bind $f.skill <<ComboboxSelected>> {set ::skill [lindex $::cyberUI::skills [%W current]]}
    bind $f.platform <<ComboboxSelected>> {set ::platform [lindex $::cyberUI::platforms [%W current]]}
    ttk::style configure Cyber.TEntry -fieldbackground #10141c -foreground #e7edf6 \
        -insertcolor #e7edf6 -padding 5
    ttk::style map Cyber.TEntry -bordercolor {focus #6cdbb1}
    ttk::entry $f.case -textvariable ::caseId -font bcUI -width 1 -style Cyber.TEntry
    grid $f.skill -row 1 -column 0 -sticky ew -padx {0 10}
    grid $f.platform -row 1 -column 1 -sticky ew -padx {0 10}
    grid $f.case -row 1 -column 2 -sticky ew
    grid $f -row 2 -column 0 -sticky ew
    ::cyberUI::note .cyber.caseHint "Usa un alias de hasta 40 caracteres sin datos personales, por ejemplo INC-42."
    grid .cyber.caseHint -row 3 -column 0 -sticky ew -pady {7 14}
    ttk::checkbutton .cyber.include -variable ::useAlerts -text "Resumir las alertas JSON seleccionadas en el editor"
    grid .cyber.include -row 4 -column 0 -sticky w
    ::cyberUI::note .cyber.limit "Hasta 200 registros y 96 000 bytes. Solo se incluirán recuentos por gravedad."
    grid .cyber.limit -row 5 -column 0 -sticky ew -pady {3 14}

    ::cyberUI::textBox .cyber.box 9 bcUI
    grid .cyber.box -row 6 -column 0 -sticky nsew
    grid rowconfigure .cyber 6 -weight 1
    ::cyberUI::note .cyber.status ""
    grid .cyber.status -row 7 -column 0 -sticky ew -pady {10 16}
    set footer .cyber.footer
    actionButton $footer.cancel "Cancelar" cyberClose ghost
    actionButton $footer.preview "Vista previa" ::cyberUI::request
    actionButton $footer.use "Usar borrador" ::cyberUI::accept primary
    pack $footer.cancel -side left
    pack $footer.use -side right
    pack $footer.preview -side right -padx 10
    grid $footer -row 8 -column 0 -sticky ew
    foreach name {skill platform caseId useAlerts} {
        trace add variable ::$name write ::cyberUI::changed
    }
    ::cyberUI::changed
    ::cyberUI::present .cyber . $f.skill
}

proc cyberClose {} {
    if {[winfo exists .cyber]} {destroy .cyber}
}

proc cyberPreview {draft} {
    if {![winfo exists .cyber]} {return}
    set requested $::cyberUI::pending
    # The host revalidates the selection just before replacing a task.
    # A cancelled replacement may keep the exact same preview.
    if {$requested eq {} && $::cyberUI::ready eq [::cyberUI::options] &&
        $draft eq [.cyber.box.text get 1.0 end-1c]} {return}
    set ::cyberUI::pending {}
    .cyber.footer.preview configure -state normal
    if {$requested ne [::cyberUI::options] || $draft eq ""} {
        ::cyberUI::changed
        return
    }
    ::cyberUI::show .cyber.box.text $draft
    set ::cyberUI::ready $requested
    .cyber.footer.use configure -state normal
    .cyber.status configure -fg #6cdbb1 -text "Solo texto. Se bloquearán adjuntos y edición. El envío requiere confirmación."
}

proc cyberError {message} {
    if {![winfo exists .cyber]} {return}
    set ::cyberUI::pending {}
    ::cyberUI::changed
    .cyber.footer.preview configure -state normal
    .cyber.status configure -text $message -fg #ff8295
}

proc ::cyberUI::copy {} {
    if {[catch {
        clipboard clear -displayof .mcp
        clipboard append -displayof .mcp -- [.mcp.box.text get 1.0 end-1c]
    }]} {
        .mcp.status configure -fg #ff8295 -text "Selecciona y copia la configuración manualmente."
    } else {
        .mcp.status configure -fg #6cdbb1 -text "Configuración copiada."
    }
}

proc mcpDialog {json} {
    if {[winfo exists .mcp]} {raise .mcp; return}
    set owner [expr {[winfo exists .cyber] ? ".cyber" : "."}]
    ::cyberUI::panel .mcp "MrGreen Cyber · MCP" $owner
    if {$owner eq ".cyber"} {
        bind .mcp <Destroy> {if {"%W" eq ".mcp" && [winfo exists .cyber]} {grab set .cyber}}
    }
    ::cyberUI::note .mcp.intro "Añade mrgreen-cyber a la configuración de tu cliente MCP de confianza. Conserva los demás servidores. Esta configuración incluye rutas locales."
    grid .mcp.intro -row 1 -column 0 -sticky ew -pady {12 16}
    ::cyberUI::textBox .mcp.box 8 bcMono
    ::cyberUI::show .mcp.box.text $json
    grid .mcp.box -row 2 -column 0 -sticky nsew
    grid rowconfigure .mcp 2 -weight 1
    ::cyberUI::note .mcp.tool "Herramienta   ·   bloodcode_alert_summary\nDevuelve recuentos por gravedad del JSON proporcionado por el cliente."
    grid .mcp.tool -row 3 -column 0 -sticky ew -pady {16 10}
    ::cyberUI::note .mcp.prompts "Prompts   ·   bloodcode_triage, bloodcode_timeline y bloodcode_remediation\nPreparan borradores defensivos para tu agente."
    grid .mcp.prompts -row 4 -column 0 -sticky ew
    ::cyberUI::note .mcp.status "Servidor local por stdio. Revisa qué datos comparte el cliente externo."
    grid .mcp.status -row 5 -column 0 -sticky ew -pady {16 12}
    actionButton .mcp.footer.close "Cerrar" {destroy .mcp} ghost
    actionButton .mcp.footer.copy "Copiar configuración" ::cyberUI::copy primary
    pack .mcp.footer.close -side left
    pack .mcp.footer.copy -side right
    grid .mcp.footer -row 6 -column 0 -sticky ew
    ::cyberUI::present .mcp $owner .mcp.footer.copy
}
