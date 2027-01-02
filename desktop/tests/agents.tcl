# Offline UI checks. Use tclsh or wish with a display (xvfb-run on Linux).
package require Tk 8.5
wm withdraw .
set native [file join [file dirname [info script]] .. native]
source -encoding utf-8 [file join $native agents.tcl]
source -encoding utf-8 [file join $native cyber.tcl]
source -encoding utf-8 [file join $native shell.tcl]
theme

# Isolate the host and clipboard. Never launch a real CLI or expose test data
# to another desktop application.
set events {}
rename clipboard originalClipboard
proc clipboard {args} {set ::clipboardArgs $args}
proc emit {action {value {}}} {lappend ::events [list $action $value]}
proc bgerror {message} {puts stderr $::errorInfo; exit 1}
proc check {condition} {
    if {![uplevel 1 [list expr $condition]]} {error "Agent panel check failed: $condition"}
}
proc selectItem {w index} {
    $w current $index
    event generate $w <<ComboboxSelected>>
    update idletasks
}
proc runTests {} {
    wm geometry . 350x440
    if {[tk windowingsystem] eq "aqua"} {wm attributes . -alpha 0.01}
    pack [agents .agents] -fill both -expand 1
    wm deiconify .
    after 50 {set ::ready 1}
    vwait ::ready
    update idletasks
    set p $::agentUI::pane
    set provider $p.fields.provider
    set literal {[set ::injected 1]; $x "á Γ" %W}
    check {$::provider == 4 && $::model eq "mrgreen/lite"}
    check {[$p.options.edit instate disabled]}
    selectItem $provider 0
    check {[winfo height $p] >= [winfo reqheight $p]}
    check {$::provider == 0 && $::model eq "mrgreen/lite"}
    set ::model mrgreen/reason
    check {![$p.options.edit instate disabled]}
    agentBinary $literal
    set ::edit 1
    set ::attach 1
    check {[$p.context cget -text] eq "Selecciona texto en el editor"}
    set ::selectionInfo "3 l\u00edneas"
    check {[$p.context cget -text] eq "Selecci\u00f3n para adjuntar  \u00b7  3 l\u00edneas"}
    set ::selectionInfo {}
    check {[$p.context cget -text] eq "Selecciona texto en el editor"}
    agentDraft $literal 1
    set ::selectionInfo "1 l\u00ednea"
    check {[$p.context cget -text] eq "Cyber  \u00b7  Sin adjuntos ni edici\u00f3n"}
    catch {$::agentUI::task edit undo}
    check {[agentTask] eq $literal && !$::attach && !$::edit}
    check {[$p.options.edit instate disabled] && [$p.options.attach instate disabled]}
    selectItem $provider 3
    check {$::program eq {} && [$p.options.edit instate disabled]}
    selectItem $provider 0
    check {$::program eq $literal}
    agentDraft {Pregunta} 0
    check {[$p.context cget -text] eq "Sin selecci\u00f3n adjunta"}
    $p.composer.chips.tests invoke
    check {[string first "Pregunta\n" [agentTask]] == 0}
    set ::attach 1
    appendReview
    check {!$::attach && !$::edit && [string first "Pregunta\n" [agentTask]] == 0}
    agentBusy 1
    check {[winfo manager $p.go.stop] eq "grid" && [winfo manager $p.go.send] eq {}}
    agentBusy 0
    agentAnswer $literal
    check {[$::agentUI::output get 1.0 end-1c] eq $literal && ![llength $::events]}
    $p.go.send invoke
    check {[lindex $::events end 0] eq "send"}

    cyberDialog
    check {[.cyber.footer.use cget -state] eq "disabled"}
    .cyber.footer.preview invoke
    check {[lindex $::events end 0] eq "preview"}
    set ::caseId INC-42
    cyberPreview {stale}
    check {[.cyber.footer.use cget -state] eq "disabled"}
    selectItem .cyber.fields.platform 2
    selectItem .cyber.fields.skill 1
    check {$::platform eq "sentinel" && $::skill eq "timeline"}
    .cyber.footer.preview invoke
    cyberPreview $literal
    check {[.cyber.box.text get 1.0 end-1c] eq $literal}
    .cyber.footer.use invoke
    check {[lindex $::events end 0] eq "accept"}
    cyberPreview $literal
    check {[.cyber.footer.use cget -state] eq "normal"}
    set ::useAlerts 1
    check {[.cyber.footer.use cget -state] eq "disabled" && [.cyber.box.text get 1.0 end-1c] eq {}}
    .cyber.footer.preview invoke
    cyberError {error}
    check {[.cyber.status cget -text] eq "error" && [.cyber.footer.use cget -state] eq "disabled"}

    mcpDialog $literal
    check {[grab current .] eq ".mcp"}
    .mcp.footer.copy invoke
    check {[lindex $::clipboardArgs end] eq $literal}
    destroy .mcp
    check {[grab current .] eq ".cyber"}
    cyberClose
    check {[trace info variable ::caseId] eq {} && $::caseId eq {}}
    check {![info exists ::injected]}
    destroy .agents
    check {[trace info variable ::selectionInfo] eq {} && [trace info variable ::attach] eq {}}
    update idletasks
    puts "Agent panel, Cyber and MCP OK, Tk [package provide Tk]"
    flush stdout
}

if {[catch {runTests} failure]} {
    puts stderr $::errorInfo
    exit 1
}
destroy .
exit 0
