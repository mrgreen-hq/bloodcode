package bloodcode;

import com.google.gson.GsonBuilder;
import com.google.gson.JsonParser;
import java.awt.*;
import java.awt.datatransfer.StringSelection;
import java.awt.event.KeyEvent;
import java.awt.geom.Path2D;
import java.util.function.Predicate;
import java.util.function.Supplier;
import javax.swing.*;
import javax.swing.border.EmptyBorder;
import javax.swing.event.DocumentEvent;
import javax.swing.event.DocumentListener;

import static bloodcode.BloodCode.*;
import static bloodcode.BloodCode.Palette.*;

/** The only transition out of the case editor is a reviewed, text-only draft. */
@SuppressWarnings("serial")
final class CyberPanel extends JPanel {
    private record Choice(String id, String title) {
        @Override public String toString() { return title; }
    }

    private final Supplier<String> selection;
    private final Predicate<String> install;
    private final JComboBox<Choice> skill = new JComboBox<>(new Choice[] {
        new Choice("triage", "Triaje"), new Choice("timeline", "Cronología"),
        new Choice("remediation", "Remediación")
    });
    private final JComboBox<Choice> platform = new JComboBox<>(new Choice[] {
        new Choice("wazuh", "Wazuh"), new Choice("elastic", "Elastic Security"),
        new Choice("sentinel", "Microsoft Sentinel")
    });
    private final JTextField caseId = new JTextField();
    private final JLabel format = note("");
    private final JLabel result = label("", MINT, 13);
    private final JButton read = button("Resumir selección", this::summarize);
    private final JButton clear = button("Guía sin alertas", this::guide);
    private final JTextArea preview = display(11, "Vista previa del borrador");
    private final JTextArea config = display(13, "Configuración de MrGreen Cyber para MCP");
    private final JLabel copyStatus = label(" ", MUTED, 13);
    private final JButton copy = primary("Copiar configuración", this::copyConfig);
    private final JButton accept = primary("Usar como borrador", this::accept);
    private final JTabbedPane pages = new JTabbedPane();
    private final JPanel actions = new JPanel(new CardLayout());
    private String draft;

    CyberPanel(Supplier<String> selection, String agent, boolean direct, Predicate<String> install) {
        super(new BorderLayout(0, 14));
        this.selection = selection;
        this.install = install;
        setBorder(new EmptyBorder(18, 22, 16, 22));
        var title = label("MrGreen Cyber", Color.WHITE, 23);
        title.setIcon(new Shield(30));
        title.setIconTextGap(10);
        var header = new JPanel(new BorderLayout());
        header.add(title);
        header.add(label("REVISIÓN LOCAL", MINT, 12), BorderLayout.EAST);
        add(header, BorderLayout.NORTH);

        pages.addTab("Preparar tarea", taskPage(agent, direct));
        pages.addTab("Conectar por MCP", mcpPage());
        add(pages);

        var footer = new JPanel(new BorderLayout());
        footer.add(button("Cerrar", this::close), BorderLayout.WEST);
        actions.add(accept, "draft");
        actions.add(copy, "copy");
        footer.add(actions, BorderLayout.EAST);
        add(footer, BorderLayout.SOUTH);
        pages.addChangeListener(event -> {
            boolean mcp = pages.getSelectedIndex() == 1;
            if (mcp) showConfig();
            ((CardLayout) actions.getLayout()).show(actions, mcp ? "copy" : "draft");
        });

        skill.addActionListener(e -> guide());
        platform.addActionListener(e -> guide());
        caseId.getDocument().addDocumentListener(new DocumentListener() {
            public void insertUpdate(DocumentEvent e) { guide(); }
            public void removeUpdate(DocumentEvent e) { guide(); }
            public void changedUpdate(DocumentEvent e) { guide(); }
        });
        guide();
    }

    void open(Component parent) {
        var dialog = new JDialog(SwingUtilities.getWindowAncestor(parent), "MrGreen Cyber",
                Dialog.ModalityType.DOCUMENT_MODAL);
        dialog.setDefaultCloseOperation(WindowConstants.DISPOSE_ON_CLOSE);
        dialog.setContentPane(this);
        dialog.getRootPane().registerKeyboardAction(e -> dialog.dispose(),
                KeyStroke.getKeyStroke(KeyEvent.VK_ESCAPE, 0), WHEN_IN_FOCUSED_WINDOW);
        dialog.pack();
        Rectangle bounds = GraphicsEnvironment.getLocalGraphicsEnvironment().getMaximumWindowBounds();
        dialog.setSize(Math.min(Math.max(dialog.getWidth(), 750), bounds.width),
                Math.min(dialog.getHeight(), bounds.height));
        dialog.setLocationRelativeTo(dialog.getOwner());
        dialog.setVisible(true);
    }

    private void close() {
        if (SwingUtilities.getWindowAncestor(this) instanceof JDialog dialog) dialog.dispose();
    }

    private static JTextArea display(int rows, String role) {
        var text = new JTextArea(rows, 48);
        text.setEditable(false);
        text.setLineWrap(true);
        text.setWrapStyleWord(true);
        text.setBackground(CANVAS);
        text.setMargin(new Insets(10, 12, 10, 12));
        text.getAccessibleContext().setAccessibleName(role);
        return text;
    }

    private static JPanel field(String title, JComponent input) {
        var field = new JPanel(new BorderLayout(0, 5));
        JLabel caption = label(title, MUTED, 13);
        caption.setLabelFor(input);
        input.getAccessibleContext().setAccessibleName(title);
        field.add(caption, BorderLayout.NORTH);
        field.add(input);
        return field;
    }

    private static JLabel note(String text) {
        var note = label(text, MUTED, 13);
        note.setFont(note.getFont().deriveFont(Font.PLAIN));
        return note;
    }

    private static JPanel stack(JComponent... rows) {
        var box = new JPanel();
        box.setLayout(new BoxLayout(box, BoxLayout.Y_AXIS));
        for (JComponent row : rows) {
            if (box.getComponentCount() > 0) box.add(Box.createVerticalStrut(6));
            row.setAlignmentX(LEFT_ALIGNMENT);
            box.add(row);
        }
        return box;
    }

    private static JPanel page() {
        var panel = new JPanel(new BorderLayout(0, 14));
        panel.setBorder(new EmptyBorder(15, 0, 0, 0));
        return panel;
    }

    private JPanel taskPage(String agent, boolean direct) {
        var page = page();
        var fields = new JPanel(new GridLayout(1, 3, 14, 0));
        fields.add(field("Tarea defensiva", skill));
        fields.add(field("Plataforma", platform));
        fields.add(field("Caso opcional", caseId));
        caseId.putClientProperty("JTextField.placeholderText", "Ej. INC-2048");
        caseId.setToolTipText("Hasta 40 letras ASCII, números, guiones o guiones bajos. Empieza con letra o número.");

        var source = new JPanel(new BorderLayout(12, 8));
        source.setBackground(CANVAS);
        source.setBorder(new EmptyBorder(12, 14, 12, 14));
        var controls = new JPanel(new FlowLayout(FlowLayout.RIGHT, 6, 0));
        controls.setOpaque(false);
        controls.add(read);
        controls.add(clear);
        var heading = new JPanel(new BorderLayout());
        heading.setOpaque(false);
        heading.add(label("ALERTAS DEL EDITOR", MUTED, 12));
        heading.add(controls, BorderLayout.EAST);
        source.add(heading, BorderLayout.NORTH);
        source.add(format);
        source.add(result, BorderLayout.SOUTH);
        read.setToolTipText("Leer una vez la selección actual. Máximo 200 alertas y 96 000 bytes.");
        clear.setToolTipText("Quitar los recuentos y preparar una guía sin alertas.");
        var top = new JPanel(new BorderLayout(0, 13));
        top.add(fields, BorderLayout.NORTH);
        top.add(source);
        page.add(top, BorderLayout.NORTH);
        page.add(field("Vista previa del borrador    /    " + agent, new JScrollPane(preview)));

        var info = stack(
                label("El borrador incluye la tarea, la plataforma y, si los añades, el caso y los recuentos.", MINT, 13),
                note("Adjunto y edición se bloquean hasta salir de Cyber o vaciar la tarea. Envía con «Revisar y enviar»."),
                label(direct ? "La API directa recibe solo el borrador que confirmes."
                        : "La CLI puede leer tu proyecto. Usa la API directa para compartir solo el borrador.",
                        direct ? MUTED : CORAL, 13));
        page.add(info, BorderLayout.SOUTH);
        return page;
    }

    private JPanel mcpPage() {
        var page = page();
        page.add(stack(
                label("Servidor local por entrada y salida estándar (stdio)", Color.WHITE, 16),
                note("1. Copia el JSON y agrega mrgreen-cyber a mcpServers en tu cliente compatible."),
                note("2. Conserva las demás entradas. Revisa las rutas antes de autorizar el arranque."),
                note("3. Usa bloodcode_alert_summary para resumir alertas JSON desde ese cliente.")),
                BorderLayout.NORTH);
        config.setFont(new Font(Font.MONOSPACED, Font.PLAIN, 13));
        page.add(field("Configuración de esta instalación", new JScrollPane(config)));
        page.add(stack(
                label("Plantillas disponibles", Color.WHITE, 14),
                note("bloodcode_triage   ·   bloodcode_timeline   ·   bloodcode_remediation"),
                label("Copiar no inicia el servidor. El cliente externo controla qué datos comparte.", MINT, 13),
                copyStatus), BorderLayout.SOUTH);
        return page;
    }

    private String skill() { return skill.getItemAt(skill.getSelectedIndex()).id(); }
    private String platform() { return platform.getItemAt(platform.getSelectedIndex()).id(); }

    private void showDraft(String text, String notice, boolean reset) {
        draft = text;
        preview.setText(text);
        preview.setCaretPosition(0);
        result.setForeground(text == null ? CORAL : MINT);
        result.setText(notice);
        clear.setEnabled(reset);
        accept.setEnabled(text != null);
    }

    // Any change to the case, task or source discards previous counts. Never
    // keep a copy of the selected JSON to reprocess it on a later UI event.
    private void guide() {
        String wrapper = platform().equals("sentinel") ? "value" : "hits.hits";
        format.setText("Selecciona un objeto, una lista JSON o un resultado con " + wrapper
                + ". Máximo 200 alertas y 96 kB.");
        boolean replaced = clear.isEnabled();
        try {
            String text = CyberTools.draft(skill(), caseId.getText(), platform(), "");
            caseId.putClientProperty("JComponent.outline", null);
            read.setEnabled(true);
            showDraft(text, replaced ? "Sin datos. Vuelve a resumir la selección para incluir recuentos."
                    : "Guía sin datos. Resumir la selección solo añade recuentos por severidad.", false);
        } catch (IllegalArgumentException invalid) {
            caseId.putClientProperty("JComponent.outline", "error");
            read.setEnabled(false);
            showDraft(null, "Usa de 1 a 40 caracteres (A–Z, a–z, 0–9, - y _). Empieza con letra o número.", false);
        }
    }

    private void summarize() {
        String json;
        try {
            json = selection.get();
        } catch (IllegalArgumentException blocked) {
            showDraft(null, "Selecciona alertas en un archivo que no contenga información sensible.", true);
            return;
        }
        if (json.isEmpty()) {
            showDraft(null, "Selecciona en el editor el JSON de las alertas que quieras resumir.", true);
            return;
        }
        try {
            String counts = CyberTools.summary(platform(), json);
            String text = CyberTools.draft(skill(), caseId.getText(), platform(), json);
            showDraft(text, counts, true);
        } catch (IllegalArgumentException invalid) {
            showDraft(null, "No se pudo resumir. Revisa el formato, la plataforma y los posibles datos sensibles.", true);
        }
    }

    private void accept() {
        if (draft != null && install.test(draft)) close();
    }

    private void showConfig() {
        copyStatus.setText(" ");
        try {
            String text = new GsonBuilder().setPrettyPrinting().create().toJson(JsonParser.parseString(CyberMcp.config()));
            if (!AgentSafety.risk(text).isEmpty()) throw new IllegalArgumentException();
            config.setText(text);
            config.setCaretPosition(0);
            copy.setEnabled(true);
        } catch (RuntimeException unavailable) {
            config.setText("No se pudo obtener la configuración de esta instalación.");
            copy.setEnabled(false);
        }
    }

    private void copyConfig() {
        try {
            Toolkit.getDefaultToolkit().getSystemClipboard().setContents(new StringSelection(config.getText()), null);
            copyStatus.setText("Configuración copiada al portapapeles.");
        } catch (IllegalStateException | SecurityException | HeadlessException unavailable) {
            copyStatus.setText("Selecciona el JSON y cópialo manualmente.");
        }
    }

    /** Vector icon for the panel entry and the dialog heading. */
    record Shield(int size) implements Icon {
        @Override public int getIconWidth() { return size; }
        @Override public int getIconHeight() { return size; }
        @Override public void paintIcon(Component component, Graphics graphics, int x, int y) {
            var g = (Graphics2D) graphics.create();
            try {
                g.translate(x, y);
                g.scale(size / 24.0, size / 24.0);
                g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
                g.setColor(MINT);
                g.setStroke(new BasicStroke(1.8f, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND));
                var shield = new Path2D.Double();
                shield.moveTo(12, 2);
                shield.lineTo(21, 5);
                shield.curveTo(21, 14, 20, 18, 12, 22);
                shield.curveTo(4, 18, 3, 14, 3, 5);
                shield.closePath();
                g.draw(shield);
                g.drawPolyline(new int[]{8, 11, 16}, new int[]{12, 15, 9}, 3);
            } finally {
                g.dispose();
            }
        }
    }
}
