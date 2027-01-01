package bloodcode;

import bloodcode.AgentClient.Provider;
import java.awt.*;
import java.io.IOException;
import java.net.URI;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.EnumMap;
import java.util.concurrent.ExecutionException;
import java.util.function.Consumer;
import javax.swing.*;
import javax.swing.border.EmptyBorder;
import javax.swing.event.DocumentEvent;
import javax.swing.event.DocumentListener;
import static bloodcode.BloodCode.*;

@SuppressWarnings("serial")
final class AgentPanel extends JPanel {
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
    private final JButton binary = button("Elegir ejecutable…", this::chooseBinary);
    private final JButton send = primary("Revisar y enviar", this::submit);
    private final JButton cancel = button("Detener", this::stop);
    private final JLabel access = label(" ", MINT, 12);
    private final JLabel state = label("RESPUESTA", MUTED, 12);
    private AgentClient client;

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
        JPanel suggestions = row(
            button("Explicar", () -> suggest("Explica este código paso a paso.")),
            button("Revisar", () -> suggest("Revisa el código. Prioriza posibles errores y su impacto.")),
            button("Pruebas", () -> suggest("Propón pruebas para los casos límite.")));
        binary.putClientProperty("html.disable", true);
        task.setName("task");
        task.getAccessibleContext().setAccessibleName("Tarea del agente");
        task.setToolTipText("Escribe una tarea y pulsa Ctrl+Intro para revisar el envío.");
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
        for (JComponent c : new JComponent[]{title, provider, model, binary, access, suggestions,
                label("TAREA    /    Ctrl+Intro", MUTED, 12), new JScrollPane(task), row(attach, edit), row(send, cancel), state}) {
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
        boolean writable = AgentClient.canEdit(selected(), name);
        edit.setEnabled(writable);
        if (!writable) edit.setSelected(false);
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

    void submit() {
        if (running()) return;
        updateAccess();
        Provider p = selected();
        String name = modelName();
        boolean write = edit.isSelected();
        Path exe = binaries.get(p);
        String prompt = task.getText().strip();
        if (prompt.isEmpty()) { focusTask(); return; }
        if (attach.isSelected()) {
            String snippet = tabs.selectedText();
            if (snippet.isEmpty()) { warn("Selecciona el fragmento que quieras compartir."); return; }
            prompt += "\n\nSelección de " + tabs.focusedPath() + "\n" + snippet;
        }
        String problem = AgentClient.validate(p, name, prompt, write);
        if (!problem.isEmpty()) { warn(problem); return; }
        if (write && tabs.hasDirty()) { warn("Guarda los cambios antes de permitir edición."); return; }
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
                    + (write ? "\nEdición autorizada en disco. Evita guardar o editar en paralelo hasta que termine." : "\nModo de consulta solicitado."))
                + (keyed ? "\nLa consulta puede generar cargos en tu cuenta de MrGreen." : "")
                + (keyed && exe != null ? "\nEl proceso de Claude recibirá tu clave." : "")
                + "\n\n" + prompt);
        preview.setCaretPosition(0);
        JPasswordField secret = new JPasswordField();
        Object[] fields = keyed ? new Object[]{new JScrollPane(preview), "Clave API de MrGreen para esta tarea", secret}
                : new Object[]{new JScrollPane(preview)};
        try {
            if (JOptionPane.showConfirmDialog(this, fields, "Confirmar envío", JOptionPane.OK_CANCEL_OPTION,
                    JOptionPane.PLAIN_MESSAGE) == JOptionPane.OK_OPTION) {
                start(p, name, prompt, write, keyed ? secret.getPassword() : null, exe);
            }
        } finally {
            secret.setText("");
        }
    }

    private void start(Provider p, String name, String prompt, boolean write, char[] key, Path exe) {
        AgentClient worker = new AgentClient();
        client = worker;
        send.setEnabled(false);
        cancel.setEnabled(true);
        state.setText("EN CURSO…");
        answer.setText("");
        new SwingWorker<String, Void>() {
            @Override protected String doInBackground() throws Exception {
                try {
                    return worker.run(p, name, prompt, write, key, root, exe);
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
                        answer.setText(cause.getMessage());
                    } else answer.setText("Revisa el modelo, la conexión y los permisos de la herramienta.");
                }
                answer.setCaretPosition(0);
                if (exe != null) { tabs.refreshChanges(); refresh.run(); }
            }
        }.execute();
    }
}
