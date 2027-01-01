package bloodcode;

import com.formdev.flatlaf.FlatDarkLaf;
import java.awt.*;
import java.awt.event.*;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Objects;
import javax.swing.*;
import javax.swing.border.EmptyBorder;
import static bloodcode.BloodCode.Palette.*;

/** One independent editor, agent and project per window. */
public final class BloodCode {
    static final String VERSION = BloodCode.class.getPackage().getImplementationVersion();

    // Command-line modes must run without initializing the desktop toolkit.
    static final class Palette {
        static final Color MINT = new Color(0x7EDAC2);
        static final Color MUTED = new Color(0xA3AFBF);
        static final Color SURFACE = new Color(0x1B1F29);
        static final Color CANVAS = new Color(0x14171F);
        static final Color CORAL = new Color(0xFF758B);
        static final Image ICON = new ImageIcon(Objects.requireNonNull(
                BloodCode.class.getResource("/bloodcode.png"))).getImage();
    }

    final JFrame frame = new JFrame();
    final EditorTabs tabs;
    final ProjectFiles files;
    final AgentPanel agents;
    private final JLabel message = label("Proyecto abierto", MUTED, 12);

    static void theme() {
        FlatDarkLaf.setup();
        UIManager.put("defaultFont", new Font(Font.SANS_SERIF, Font.PLAIN, 14));
        UIManager.put("Component.arc", 10);
        UIManager.put("Button.arc", 10);
        UIManager.put("Button.background", new Color(0x303646));
        UIManager.put("Button.hoverBackground", new Color(0x394154));
        UIManager.put("Button.default.foreground", CANVAS);
        UIManager.put("Component.borderColor", new Color(0x40485A));
        UIManager.put("Component.focusColor", MINT);
        UIManager.put("TabbedPane.underlineColor", CORAL);
        UIManager.put("SplitPane.dividerSize", 5);
        for (String name : new String[]{"Panel", "MenuBar", "TabbedPane", "Viewport", "ScrollPane"}) {
            UIManager.put(name + ".background", SURFACE);
        }
        for (String name : new String[]{"TextField", "TextArea", "Tree", "List", "ComboBox"}) {
            UIManager.put(name + ".background", CANVAS);
        }
    }

    static JLabel label(String text, Color color, int size) {
        JLabel label = new JLabel();
        label.putClientProperty("html.disable", true);
        label.setText(text);
        label.setForeground(color);
        label.setFont(label.getFont().deriveFont(Font.BOLD, (float) size));
        return label;
    }

    static JButton button(String text, Runnable action) {
        JButton button = new JButton(text);
        button.addActionListener(e -> action.run());
        return button;
    }

    static JButton primary(String text, Runnable action) {
        JButton b = button(text, action);
        b.setForeground(CANVAS);
        b.setBackground(MINT);
        b.setFont(b.getFont().deriveFont(Font.BOLD));
        return b;
    }

    private static void item(JMenu menu, String title, String keys, Runnable action) {
        JMenuItem item = new JMenuItem(title);
        item.setAccelerator(KeyStroke.getKeyStroke(keys));
        item.addActionListener(e -> action.run());
        menu.add(item);
    }

    private JMenuBar menu() {
        JMenuBar bar = new JMenuBar();
        JMenu file = bar.add(new JMenu("Archivo"));
        item(file, "Abrir proyecto…", "ctrl shift O", () -> choose(frame));
        item(file, "Buscar archivo", "ctrl P", files::focusFilter);
        item(file, "Nuevo", "ctrl N", tabs::create);
        item(file, "Guardar", "ctrl S", this::save);
        item(file, "Guardar copia…", "ctrl shift S", () -> { tabs.saveCopy(); files.refresh(); });
        item(file, "Recargar", "ctrl shift R", tabs::reload);
        item(file, "Cerrar pestaña", "ctrl W", tabs::closeCurrent);
        item(file, "Cerrar proyecto", "ctrl shift W", this::close);
        JMenu edit = bar.add(new JMenu("Editor"));
        item(edit, "Deshacer", "ctrl Z", tabs::undo);
        item(edit, "Rehacer", "ctrl Y", tabs::redo);
        item(edit, "Buscar", "ctrl F", tabs::find);
        item(edit, "Siguiente", "F3", tabs::findNext);
        item(edit, "Ir a línea…", "ctrl G", tabs::goToLine);
        JMenu agent = bar.add(new JMenu("Agentes"));
        item(agent, "Escribir tarea", "ctrl L", agents::focusTask);
        item(agent, "MrGreen Cyber…", "ctrl alt U", agents::openCyber);
        item(agent, "Revisión de seguridad…", "ctrl shift U", agents::reviewSafety);
        item(agent, "Revisar y enviar…", "ctrl ENTER", agents::submit);
        item(agent, "Detener", "ctrl shift PERIOD", agents::stop);
        item(agent, "Abrir chat web", "ctrl shift I", agents::chat);
        bar.add(Box.createHorizontalGlue());
        bar.add(label("BloodCode   /   " + VERSION + "     ", MUTED, 12));
        return bar;
    }

    private void save() {
        if (tabs.save()) files.refresh();
    }

    private void close() {
        if (agents.running()) {
            JOptionPane.showMessageDialog(frame, "Detén la tarea antes de cerrar el proyecto.");
        } else if (tabs.closeAll()) {
            frame.dispose();
        }
    }

    private static JSplitPane split(Component left, Component right, double weight) {
        JSplitPane s = new JSplitPane(JSplitPane.HORIZONTAL_SPLIT, left, right);
        s.setResizeWeight(weight);
        s.setBorder(null);
        s.setContinuousLayout(true);
        return s;
    }

    BloodCode(Path root) {
        tabs = new EditorTabs(root, message::setText);
        files = new ProjectFiles(root, tabs::open, message::setText);
        agents = new AgentPanel(root, tabs, files::refresh, message::setText);
        frame.setTitle(root + "  —  BloodCode");
        frame.setIconImage(ICON);
        frame.setJMenuBar(menu());
        frame.setDefaultCloseOperation(WindowConstants.DO_NOTHING_ON_CLOSE);
        frame.addWindowListener(new WindowAdapter() {
            @Override public void windowClosing(WindowEvent e) { close(); }
        });
        JPanel toolbar = new JPanel(new BorderLayout(14, 0));
        toolbar.setBorder(new EmptyBorder(9, 14, 9, 12));
        JLabel name = label("  " + (root.getFileName() == null ? root : root.getFileName()), Color.WHITE, 17);
        name.setIcon(new ImageIcon(ICON.getScaledInstance(30, 30, Image.SCALE_SMOOTH)));
        toolbar.add(name);
        JPanel buttons = new JPanel(new FlowLayout(FlowLayout.RIGHT, 6, 0));
        buttons.add(button("Abrir proyecto", () -> choose(frame)));
        buttons.add(button("Nuevo", tabs::create));
        buttons.add(button("Guardar", this::save));
        toolbar.add(buttons, BorderLayout.EAST);
        frame.add(toolbar, BorderLayout.NORTH);
        files.setMinimumSize(new Dimension(130, 150));
        files.setPreferredSize(new Dimension(226, 400));
        tabs.setMinimumSize(new Dimension(240, 150));
        tabs.setPreferredSize(new Dimension(600, 400));
        JSplitPane workspace = split(files, tabs, 0);
        frame.add(split(workspace, agents, 1));
        JPanel status = new JPanel(new BorderLayout(12, 0));
        status.setBorder(new EmptyBorder(6, 16, 6, 16));
        status.add(message);
        status.add(label("UTF-8    /    Ctrl+P   Archivos    ·    Ctrl+L   Tarea", MINT, 12), BorderLayout.EAST);
        frame.add(status, BorderLayout.SOUTH);
        Rectangle screen = GraphicsEnvironment.getLocalGraphicsEnvironment().getMaximumWindowBounds();
        frame.setMinimumSize(new Dimension(Math.min(880, screen.width), Math.min(560, screen.height)));
        frame.setSize(Math.min(1360, screen.width), Math.min(840, screen.height));
        frame.setLocationRelativeTo(null);
    }

    private static boolean open(Component parent, Path project) {
        try {
            Path root = project.toRealPath();
            if (!Files.isDirectory(root) || !Files.isReadable(root)) throw new IOException();
            new BloodCode(root).frame.setVisible(true);
            return true;
        } catch (IOException e) {
            JOptionPane.showMessageDialog(parent, "Elige una carpeta con permiso de lectura.");
            return false;
        }
    }

    static JFileChooser picker() {
        return new JFileChooser() {
            @Override public String getName(java.io.File file) {
                String name = super.getName(file);
                return name != null && name.startsWith("<") ? "./" + name : name;
            }
        };
    }

    private static boolean choose(Component parent) {
        JFileChooser picker = picker();
        picker.setFileSelectionMode(JFileChooser.DIRECTORIES_ONLY);
        picker.setDialogTitle("Abrir carpeta de confianza");
        return picker.showOpenDialog(parent) == JFileChooser.APPROVE_OPTION
                && open(parent, picker.getSelectedFile().toPath());
    }

    private static void welcome() {
        JFrame welcome = new JFrame("BloodCode");
        welcome.setIconImage(ICON);
        welcome.setDefaultCloseOperation(WindowConstants.DISPOSE_ON_CLOSE);
        JPanel content = new JPanel();
        content.setLayout(new BoxLayout(content, BoxLayout.Y_AXIS));
        content.setBorder(new EmptyBorder(42, 56, 42, 56));
        JLabel brand = label("BloodCode", Color.WHITE, 35);
        brand.setIcon(new ImageIcon(ICON.getScaledInstance(66, 66, Image.SCALE_SMOOTH)));
        JComponent[] items = {brand, label("Tu código y tus agentes, en un solo lugar.", MUTED, 15),
            primary("Abrir carpeta de confianza…", () -> { if (choose(welcome)) welcome.dispose(); }),
            label("MRGREEN    /    " + VERSION + "    ·    VERSIÓN PRELIMINAR", MINT, 11)};
        for (JComponent item : items) {
            if (item != brand) content.add(Box.createVerticalStrut(22));
            item.setAlignmentX(Component.CENTER_ALIGNMENT);
            content.add(item);
        }
        welcome.add(content);
        welcome.pack();
        welcome.setLocationRelativeTo(null);
        welcome.setVisible(true);
    }

    private static void smoke() throws Exception {
        Path dir = Files.createTempDirectory("bloodcode-test").toRealPath();
        Path file = dir.resolve("Hello.java");
        try {
            Files.writeString(file, "class Hello {}\n");
            SwingUtilities.invokeAndWait(() -> {
                BloodCode app = new BloodCode(dir);
                try {
                    app.frame.setVisible(true);
                    app.tabs.open(file);
                    if (!app.frame.isShowing() || !"Hello.java".equals(app.tabs.focusedPath())
                            || app.tabs.hasDirty() || app.agents.running() || VERSION == null) {
                        throw new IllegalStateException("Desktop smoke test failed");
                    }
                } finally {
                    app.frame.dispose();
                }
            });
        } finally {
            Files.deleteIfExists(file);
            Files.deleteIfExists(dir);
        }
        System.out.println("BloodCode " + VERSION + " desktop OK");
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 1 && args[0].equals("--cyber-mcp")) {
            CyberMcp.serve(System.in, System.out);
            return;
        }
        if (args.length == 1 && args[0].equals("--version")) {
            System.out.println("BloodCode " + VERSION);
            return;
        }
        SwingUtilities.invokeAndWait(BloodCode::theme);
        if (args.length == 1 && args[0].equals("--smoke-test")) {
            smoke();
            System.exit(0);
        } else {
            SwingUtilities.invokeLater(() -> {
                if (args.length == 0 || !open(null, Path.of(args[0]))) welcome();
            });
        }
    }
}
