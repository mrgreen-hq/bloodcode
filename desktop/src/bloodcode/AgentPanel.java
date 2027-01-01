package bloodcode;

import bloodcode.AgentClient.Draft;
import bloodcode.AgentClient.Provider;
import java.awt.*;
import java.io.IOException;
import java.net.URI;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.EnumMap;
import java.util.concurrent.ExecutionException;
import java.util.function.BooleanSupplier;
import java.util.function.Consumer;
import javax.swing.*;
import javax.swing.border.EmptyBorder;
import javax.swing.event.DocumentEvent;
import javax.swing.event.DocumentListener;
import javax.swing.text.AbstractDocument;
import javax.swing.text.AttributeSet;
import javax.swing.text.BadLocationException;
import javax.swing.text.DocumentFilter;
import static bloodcode.BloodCode.*;
import static bloodcode.BloodCode.Palette.*;

@SuppressWarnings("serial")
final class AgentPanel extends JPanel {
    private static final String SECURITY_TASK =
            "Revisa solo el fragmento compartido. ¿Qué permisos requiere y qué datos lee, guarda o transmite? "
            + "Propón cómo reducir los permisos y proteger esos datos. "
            + "No ejecutes comandos, no modifiques archivos y omite cualquier secreto.";
    private final Path root;
    private final EditorTabs tabs;
    private final Runnable refresh;
    private final Consumer<String> status;
    private final EnumMap<Provider, Path> binaries = new EnumMap<>(Provider.class);
    private final JComboBox<String> provider = new JComboBox<>(new String[]{
            "MrGreen  ·  API directa", "Claude Code", "Codex", "OpenCode", "Antigravity"});
    private final JComboBox<String> model = new JComboBox<>();
    private final JTextArea task = area(5, true);
    private final JTextArea answer = area(7, false);
    private final JCheckBox attach = new JCheckBox("Adjuntar selección");
    private final JCheckBox edit = new JCheckBox("Permitir edición");
    private final JButton leaveCyber = button("Salir de Cyber", () -> setCyberMode(false));
    private final JButton binary = button("Elegir ejecutable…", this::chooseBinary);
    private final JButton send = primary("Revisar y enviar", this::submit);
    private final JButton cancel = button("Detener", this::stop);
    private final JLabel access = label(" ", MINT, 12);
    private final JLabel state = label("RESPUESTA", MUTED, 12);
    private AgentClient client;
    private boolean cyberMode;

    private static JTextArea area(int rows, boolean editable) {
        JTextArea text = new JTextArea(rows, 20);
        text.setEditable(editable);
        text.setLineWrap(true);
        text.setWrapStyleWord(true);
        text.setMargin(new Insets(8, 9, 8, 9));
        text.setBackground(CANVAS);
        return text;
    }

    private static JPanel row(Component... children) {
        JPanel panel = new JPanel(new GridLayout(1, children.length, 5, 0));
        for (Component child : children) panel.add(child);
        return panel;
    }

    AgentPanel(Path root, EditorTabs tabs, Runnable refresh, Consumer<String> status) {
        super(new BorderLayout(0, 8));
        this.root = root;
        this.tabs = tabs;
        this.refresh = refresh;
        this.status = status;
        setPreferredSize(new Dimension(368, 500));
        setMinimumSize(new Dimension(301, 150));
        setBorder(new EmptyBorder(8, 12, 8, 12));
        JPanel top = new JPanel();
        top.setLayout(new BoxLayout(top, BoxLayout.Y_AXIS));
        JPanel title = new JPanel(new BorderLayout());
        title.add(label("AGENTES", CORAL, 13));
        title.add(button("Chat web ↗", this::chat), BorderLayout.EAST);
        JButton cyber = button("MrGreen Cyber…", this::openCyber);
        cyber.setForeground(MINT);
        cyber.setBackground(new Color(0x213B38));
        cyber.setIcon(new CyberPanel.Shield(17));
        cyber.setIconTextGap(8);
        cyber.setToolTipText("Preparar una revisión defensiva o conectar por MCP   ·   Ctrl+Alt+U");
        var taskHeading = new JPanel(new BorderLayout());
        taskHeading.add(label("TAREA    /    Ctrl+Intro", MUTED, 12));
        taskHeading.add(leaveCyber, BorderLayout.EAST);
        leaveCyber.setToolTipText("Conservar el borrador y habilitar los controles de adjunto y edición.");
        JPanel suggestions = row(
            button("Explicar", () -> suggest("Explica este código paso a paso.")),
            button("Revisar", () -> suggest("Revisa el código. Prioriza posibles errores y su impacto.")),
            button("Pruebas", () -> suggest("Propón pruebas para los casos límite.")));
        binary.putClientProperty("html.disable", true);
        task.setName("task");
        task.getAccessibleContext().setAccessibleName("Tarea del agente");
        task.setToolTipText("Escribe una tarea y pulsa Ctrl+Intro para revisar el envío.");
        // A paste over the whole draft produces a temporary removal event. Only
        // release the permissions lock when the completed operation left no text.
        ((AbstractDocument) task.getDocument()).setDocumentFilter(new DocumentFilter() {
            private void afterEdit(FilterBypass buffer) {
                if (cyberMode && buffer.getDocument().getLength() == 0) setCyberMode(false);
            }
            @Override public void remove(FilterBypass buffer, int offset, int length) throws BadLocationException {
                super.remove(buffer, offset, length);
                afterEdit(buffer);
            }
            @Override public void replace(FilterBypass buffer, int offset, int length, String text,
                                          AttributeSet attributes) throws BadLocationException {
                super.replace(buffer, offset, length, text, attributes);
                afterEdit(buffer);
            }
        });
        ((JTextField) model.getEditor().getEditorComponent()).getDocument().addDocumentListener(new DocumentListener() {
            public void insertUpdate(DocumentEvent e) { updateAccess(); }
            public void removeUpdate(DocumentEvent e) { updateAccess(); }
            public void changedUpdate(DocumentEvent e) { updateAccess(); }
        });
        provider.addActionListener(e -> changeProvider());
        DefaultListCellRenderer plain = new DefaultListCellRenderer();
        plain.putClientProperty("html.disable", true);
        model.setRenderer(plain);
        model.addActionListener(e -> updateAccess());
        model.setToolTipText("En las CLI puedes dejar el modelo vacío para usar el predeterminado.");
        for (JComponent c : new JComponent[]{title, provider, model, binary, access, cyber, suggestions,
                taskHeading, new JScrollPane(task), row(attach, edit), row(send, cancel), state}) {
            c.setAlignmentX(LEFT_ALIGNMENT);
            c.setMaximumSize(new Dimension(Integer.MAX_VALUE, c.getPreferredSize().height));
            top.add(c);
            top.add(Box.createVerticalStrut(7));
        }
        JPanel content = new JPanel(new BorderLayout());
        content.add(top, BorderLayout.NORTH);
        content.add(new JScrollPane(answer));
        JScrollPane scroll = new JScrollPane(content, JScrollPane.VERTICAL_SCROLLBAR_AS_NEEDED,
                JScrollPane.HORIZONTAL_SCROLLBAR_NEVER);
        scroll.setBorder(null);
        scroll.getVerticalScrollBar().setUnitIncrement(20);
        add(scroll);
        cancel.setEnabled(false);
        leaveCyber.setVisible(false);
        changeProvider();
    }

    private Provider selected() { return Provider.values()[provider.getSelectedIndex()]; }

    private String modelName() {
        Object item = model.isEditable() ? model.getEditor().getItem() : model.getSelectedItem();
        return item == null ? "" : item.toString();
    }

    private void changeProvider() {
        Provider p = selected();
        model.setEditable(p != Provider.MRGREEN);
        model.setModel(new DefaultComboBoxModel<>(AgentClient.models(p).toArray(String[]::new)));
        model.setSelectedIndex(0);
        binary.setVisible(p != Provider.MRGREEN);
        Path exe = binaries.get(p);
        binary.setText(exe == null ? "Elegir ejecutable…" : "Cambiar ejecutable · " + exe.getFileName());
        binary.setToolTipText(exe == null ? null : exe.toString());
        edit.setSelected(false);
        attach.setSelected(false);
        updateAccess();
    }

    private void updateAccess() {
        String name = modelName();
        boolean writable = !cyberMode && AgentClient.canEdit(selected(), name);
        edit.setEnabled(writable);
        if (!writable && !cyberMode) edit.setSelected(false);
        access.setText(AgentClient.LITE.equals(name) ? "Sin clave   ·   Lite en activación"
                : AgentClient.requiresKey(selected(), name) ? "Clave de MrGreen por tarea"
                : "Cuenta configurada en la CLI");
    }

    private void chooseBinary() {
        JFileChooser chooser = picker();
        chooser.setDialogTitle("Selecciona un ejecutable de confianza");
        if (chooser.showOpenDialog(this) == JFileChooser.APPROVE_OPTION) {
            Path path = chooser.getSelectedFile().toPath().toAbsolutePath();
            binaries.put(selected(), path);
            binary.setToolTipText(path.toString());
            binary.setText("Cambiar ejecutable · " + path.getFileName());
        }
    }

    private void suggest(String text) {
        if (!task.getText().isBlank()) task.append("\n");
        task.append(text);
        focusTask();
    }

    void focusTask() { task.requestFocusInWindow(); }

    void openCyber() {
        var panel = new CyberPanel(this::cyberSelection, (String) provider.getSelectedItem(), selected() == Provider.MRGREEN,
                text -> useCyberDraft(text, this::confirmReplacement));
        panel.open(this);
    }

    String cyberSelection() {
        String relative = tabs.focusedPath();
        if (relative.isEmpty() || AgentSafety.sensitiveAttachment(root.resolve(relative).toString())
                || !AgentSafety.risk(relative).isEmpty()) throw new IllegalArgumentException();
        return tabs.selectedText();
    }

    private boolean confirmReplacement() {
        String[] choices = {"Conservar", "Reemplazar"};
        return JOptionPane.showOptionDialog(this,
                "Ya hay texto en la tarea. ¿Reemplazarlo por el borrador de MrGreen Cyber?",
                "Reemplazar borrador", JOptionPane.DEFAULT_OPTION, JOptionPane.WARNING_MESSAGE,
                null, choices, choices[0]) == 1;
    }

    boolean useCyberDraft(String text, BooleanSupplier confirm) {
        if (text == null || text.isBlank() || !AgentSafety.risk(text).isEmpty()) return false;
        if (!task.getText().isBlank() && !confirm.getAsBoolean()) return false;
        task.setText(text);
        setCyberMode(true);
        task.setCaretPosition(0);
        status.accept("MrGreen Cyber · Solo texto · Borrador sin enviar");
        SwingUtilities.invokeLater(this::focusTask);
        return true;
    }

    private void setCyberMode(boolean enabled) {
        cyberMode = enabled;
        leaveCyber.setVisible(enabled);
        attach.setSelected(false);
        edit.setSelected(false);
        attach.setEnabled(!enabled);
        String hint = enabled ? "Vacía la tarea o sal de Cyber para cambiar estos permisos." : null;
        attach.setToolTipText(hint);
        edit.setToolTipText(hint);
        updateAccess();
        if (!enabled) status.accept("Modo Cyber desactivado · Sin adjunto ni edición");
    }

    void chat() {
        try {
            Desktop.getDesktop().browse(URI.create("https://chat.mrgreen.sh/"));
        } catch (IOException | UnsupportedOperationException | SecurityException e) {
            warn("Abre https://chat.mrgreen.sh/ en tu navegador.");
        }
    }

    boolean running() { return client != null; }

    void stop() {
        if (running()) {
            client.cancel();
            state.setText("DETENIENDO…");
        }
    }

    private void warn(String text) {
        JOptionPane.showMessageDialog(this, text, "Agentes", JOptionPane.WARNING_MESSAGE);
    }

    private Draft draft() {
        String prompt = task.getText().strip();
        String path = null;
        if (!cyberMode && attach.isSelected()) {
            String relative = tabs.focusedPath();
            path = relative.isEmpty() ? "" : root.resolve(relative).toString();
            if (!AgentSafety.sensitiveAttachment(path)) {
                String snippet = tabs.selectedText();
                if (snippet.isEmpty()) path = "";
                else prompt += "\n\nSelección de " + relative + "\n" + snippet;
            }
        }
        return new Draft(selected(), modelName(), prompt, edit.isSelected(), path);
    }

    private String problem(Draft draft) {
        if (cyberMode && (attach.isSelected() || draft.edit())) {
            return "Cyber admite solo texto. Vacía la tarea o usa «Salir de Cyber» para cambiar los permisos.";
        }
        String issue = draft.problem();
        if (!issue.isEmpty()) return issue;
        // A selection can be inspected on its own, but sending requires a task.
        if (task.getText().isBlank()) return "Escribe una tarea.";
        if (draft.edit() && tabs.hasDirty()) return "Guarda los cambios antes de permitir edición.";
        return "";
    }

    /** Report metadata only. Never interpolate the draft, selection or local paths. */
    String safetyReport() {
        Draft draft = draft();
        String issue = problem(draft);
        Provider p = draft.provider();
        String name = draft.model();
        String destination = AgentClient.destination(p, name);
        boolean keyed = AgentClient.requiresKey(p, name);
        String modelInfo = destination.isEmpty() ? "Modelo no válido" : name.isEmpty() ? "Predeterminado" : name;
        String auth = destination.isEmpty() ? "Por determinar"
                : keyed ? "Clave de MrGreen por tarea. Puede generar cargos."
                : AgentClient.LITE.equals(name) ? "Lite sin clave personal" : "Cuenta de la CLI";
        String editing = cyberMode ? "Desactivada por Cyber" : !AgentClient.canEdit(p, name) ? "No disponible"
                : draft.edit() ? "Solicitada en disco" : "Desactivada";
        String attachment = cyberMode ? "Desactivado por Cyber" : draft.attachment() == null ? "Ninguno"
                : draft.attachment().isEmpty() ? "Falta seleccionar texto"
                : AgentSafety.sensitiveAttachment(draft.attachment()) ? "Bloqueado por la ruta del archivo"
                : "Selección y ruta relativa";
        String client = p == Provider.MRGREEN ? "La API recibe solo el texto revisado."
                : "La CLI se ejecuta con tus permisos y recibe el texto en sus argumentos. "
                  + "Puede acceder al proyecto y transmitir datos."
                  + (keyed ? " Claude recibe la clave en el entorno del proceso." : "")
                  + (binaries.containsKey(p) ? "" : " Falta elegir el ejecutable.");
        return (issue.isEmpty() ? "Sin coincidencias en los controles locales." : "Envío bloqueado. " + issue)
                + "\n\n" + provider.getSelectedItem() + "   /   " + modelInfo
                + "\nDestino   ·   " + (destination.isEmpty() ? "Por determinar" : destination)
                + "\nAcceso   ·   " + auth
                + "\nEdición   ·   " + editing
                + "\nAdjunto   ·   " + attachment
                + "\n\n" + client
                + "\n\nEsta revisión local no envía datos. Puede omitir secretos. Comprueba el texto antes de enviarlo.";
    }

    void reviewSafety() {
        JTextArea report = area(17, false);
        report.setColumns(46);
        report.setText(safetyReport() + "\n\nPuedes añadir esta tarea al borrador con la edición desactivada."
                + "\n\n" + SECURITY_TASK);
        report.setCaretPosition(0);
        String[] options = {"Cerrar", "Añadir al borrador"};
        int choice = JOptionPane.showOptionDialog(this, new JScrollPane(report), "Revisión de seguridad",
                JOptionPane.DEFAULT_OPTION, JOptionPane.PLAIN_MESSAGE, null, options, options[0]);
        if (choice == 1) addSafetyTask();
    }

    void addSafetyTask() {
        edit.setSelected(false);
        suggest(SECURITY_TASK);
    }

    void submit() {
        if (running()) return;
        updateAccess();
        Draft draft = draft();
        if (draft.prompt().isEmpty()) { focusTask(); return; }
        String problem = problem(draft);
        if (!problem.isEmpty()) { warn(problem); return; }
        Provider p = draft.provider();
        String name = draft.model();
        Path exe = binaries.get(p);
        if (p != Provider.MRGREEN && exe == null) { chooseBinary(); exe = binaries.get(p); }
        if (p != Provider.MRGREEN && exe == null) return;
        JTextArea preview = area(14, false);
        preview.setColumns(46);
        boolean keyed = AgentClient.requiresKey(p, name);
        preview.setText(provider.getSelectedItem() + "   /   " + (name.isEmpty() ? "Predeterminado" : name)
                + "\n" + AgentClient.destination(p, name)
                + (exe == null ? "\nSolo se enviará el texto de abajo."
                    : "\nEjecutable: " + exe + "\nCarpeta: " + root
                    + "\nUsa solo herramientas de confianza. La CLI es un proceso local con tus permisos."
                    + (draft.edit() ? "\nEdición autorizada en disco. Evita guardar o editar en paralelo hasta que termine." : "\nModo de consulta solicitado."))
                + (keyed ? "\nLa consulta puede generar cargos en tu cuenta de MrGreen." : "")
                + (keyed && exe != null ? "\nEl proceso de Claude recibirá tu clave." : "")
                + "\n\n" + draft.prompt());
        preview.setCaretPosition(0);
        JPasswordField secret = new JPasswordField();
        Object[] fields = keyed ? new Object[]{new JScrollPane(preview), "Clave API de MrGreen para esta tarea", secret}
                : new Object[]{new JScrollPane(preview)};
        try {
            if (JOptionPane.showConfirmDialog(this, fields, "Confirmar envío", JOptionPane.OK_CANCEL_OPTION,
                    JOptionPane.PLAIN_MESSAGE) == JOptionPane.OK_OPTION) {
                start(draft, keyed ? secret.getPassword() : null, exe);
            }
        } finally {
            secret.setText("");
        }
    }

    private void start(Draft draft, char[] key, Path exe) {
        AgentClient worker = new AgentClient();
        client = worker;
        send.setEnabled(false);
        cancel.setEnabled(true);
        state.setText("EN CURSO…");
        answer.setText("");
        new SwingWorker<String, Void>() {
            @Override protected String doInBackground() throws Exception {
                try {
                    return worker.run(draft, key, root, exe);
                } finally {
                    if (key != null) Arrays.fill(key, '\0');
                }
            }

            @Override protected void done() {
                client = null;
                send.setEnabled(true);
                cancel.setEnabled(false);
                state.setText("RESPUESTA");
                try {
                    answer.setText(get());
                    status.accept("Tarea completada");
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                } catch (ExecutionException e) {
                    Throwable cause = e.getCause();
                    state.setText("TAREA INTERRUMPIDA");
                    if (cause instanceof InterruptedException) answer.setText("Tarea detenida.");
                    else if (cause instanceof IllegalArgumentException || cause instanceof IOException) {
                        // Even a local file error can quote a path that contains a credential.
                        String detail = cause.getMessage();
                        answer.setText(detail != null && AgentSafety.risk(detail).isEmpty()
                                ? detail : "No se pudo completar la tarea. Se ocultó el detalle del error.");
                    } else answer.setText("Revisa el modelo, la conexión y los permisos de la herramienta.");
                }
                answer.setCaretPosition(0);
                if (exe != null) { tabs.refreshChanges(); refresh.run(); }
            }
        }.execute();
    }
}
