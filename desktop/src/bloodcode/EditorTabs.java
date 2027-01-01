package bloodcode;

import java.awt.BorderLayout;
import java.awt.CardLayout;
import java.awt.Color;
import java.awt.Font;
import java.awt.GridBagLayout;
import java.awt.GridLayout;
import java.awt.Insets;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.CharBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.FileAlreadyExistsException;
import java.nio.file.Files;
import java.nio.file.InvalidPathException;
import java.nio.file.Path;
import java.nio.file.attribute.BasicFileAttributes;
import java.nio.file.attribute.PosixFileAttributeView;
import java.nio.file.attribute.PosixFilePermission;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Objects;
import java.util.function.BiConsumer;
import java.util.function.Consumer;
import javax.swing.BorderFactory;
import javax.swing.JButton;
import javax.swing.JCheckBox;
import javax.swing.JLabel;
import javax.swing.JOptionPane;
import javax.swing.JPanel;
import javax.swing.JTabbedPane;
import javax.swing.JTextField;
import javax.swing.KeyStroke;
import javax.swing.event.DocumentEvent;
import javax.swing.event.DocumentListener;
import javax.swing.text.BadLocationException;

import org.fife.ui.rsyntaxtextarea.RSyntaxTextArea;
import org.fife.ui.rsyntaxtextarea.Theme;
import org.fife.ui.rtextarea.RTextScrollPane;
import org.fife.ui.rtextarea.SearchContext;
import org.fife.ui.rtextarea.SearchEngine;

import static java.nio.file.LinkOption.NOFOLLOW_LINKS;
import static java.nio.file.StandardCopyOption.ATOMIC_MOVE;
import static java.nio.file.StandardCopyOption.REPLACE_EXISTING;
import static org.fife.ui.rsyntaxtextarea.SyntaxConstants.*;

/** A window owns its open documents, undo histories and last-read disk versions. */
@SuppressWarnings("serial") // Window state is never serialized.
public final class EditorTabs extends JPanel {
    private static final int LIMIT = 8 * 1024 * 1024;
    private static final Color CANVAS = new Color(0x14171F);
    private final Path root;
    private final Consumer<String> status;
    private final JTabbedPane tabs = new JTabbedPane();
    private final LinkedHashMap<Path, Tab> documents = new LinkedHashMap<>();
    private final CardLayout pages = new CardLayout();
    private final JPanel content = new JPanel(pages);
    private final JPanel search = new JPanel(new BorderLayout(4, 0));
    private final JTextField query = new JTextField();
    private final JTextField replacement = new JTextField();
    private final JCheckBox matchCase = new JCheckBox("Aa");

    public EditorTabs(Path root, Consumer<String> status) {
        super(new BorderLayout());
        this.root = root;
        this.status = status;
        tabs.setTabLayoutPolicy(JTabbedPane.SCROLL_TAB_LAYOUT);
        tabs.putClientProperty("JTabbedPane.tabClosable", true);
        tabs.putClientProperty("JTabbedPane.tabCloseToolTipText", "Cerrar pestaña");
        tabs.putClientProperty("JTabbedPane.tabCloseCallback",
                (BiConsumer<JTabbedPane, Integer>) (pane, index) -> close(tabAt(index)));
        tabs.addChangeListener(e -> {
            if (current() != null) status.accept("Archivo · " + focusedPath());
        });
        var welcome = new JPanel(new GridBagLayout());
        welcome.setBackground(CANVAS);
        var message = new JPanel(new GridLayout(0, 1, 0, 8));
        message.setOpaque(false);
        var title = new JLabel("BloodCode");
        title.setFont(title.getFont().deriveFont(Font.BOLD, 29f));
        title.setForeground(new Color(0xEEF2FA));
        message.add(title);
        message.add(new JLabel("Ctrl+P     Buscar en el proyecto"));
        message.add(new JLabel("Ctrl+N     Crear un archivo"));
        welcome.add(message);
        content.add(welcome, "welcome");
        content.add(tabs, "documents");
        add(content);
        setupSearch();
    }

    // Only LF is stored in the editor. Comparing the whole Page also detects
    // an external change that only affects the BOM or line terminators.
    record Page(String text, boolean bom, String eol) {
        // A one-line file without a final newline carries no EOL information.
        boolean sameBytes(Page other) {
            return bom == other.bom && text.equals(other.text)
                    && (text.indexOf('\n') < 0 || eol.equals(other.eol));
        }

        ByteBuffer encode() throws IOException {
            if (text.length() > LIMIT || text.indexOf('\0') != -1 || text.indexOf('\r') != -1)
                throw new IOException("Revisa el tamaño, los caracteres nulos y los saltos de línea.");
            String output = (bom ? "\uFEFF" : "") + text.replace("\n", eol);
            var bytes = StandardCharsets.UTF_8.newEncoder().encode(CharBuffer.wrap(output));
            if (bytes.remaining() > LIMIT) throw new IOException("El archivo supera 8 MiB.");
            return bytes;
        }
    }

    static Path checked(Path root, Path input) throws IOException {
        Path file = root.resolve(input).normalize();
        if (file.equals(root) || !file.startsWith(root))
            throw new IOException("Selecciona un archivo dentro del proyecto.");
        Path relative = root.relativize(file);
        Path dir = root;
        for (Path part : relative) {
            var attrs = Files.readAttributes(dir, BasicFileAttributes.class, NOFOLLOW_LINKS);
            if (!attrs.isDirectory() || attrs.isSymbolicLink() || attrs.isOther())
                throw new IOException("Usa una carpeta existente y sin enlaces.");
            dir = dir.resolve(part);
        }
        return file;
    }

    static Page read(Path root, Path input) throws IOException {
        Path path = checked(root, input);
        var attrs = Files.readAttributes(path, BasicFileAttributes.class, NOFOLLOW_LINKS);
        if (!attrs.isRegularFile() || attrs.isOther()) throw new IOException("Abre un archivo normal, sin enlaces.");
        if (attrs.size() > LIMIT) throw new IOException("El archivo supera 8 MiB.");
        byte[] bytes;
        try (var stream = Files.newInputStream(path, NOFOLLOW_LINKS)) {
            bytes = stream.readNBytes(LIMIT + 1);
        }
        if (bytes.length > LIMIT) throw new IOException("El archivo supera 8 MiB.");
        String text = StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(bytes)).toString();
        if (text.indexOf('\0') != -1) throw new IOException("El archivo contiene datos binarios.");
        boolean bom = text.startsWith("\uFEFF");
        if (bom) text = text.substring(1);
        if (text.indexOf('\r') < 0)
            return new Page(text, bom, text.indexOf('\n') < 0 ? System.lineSeparator() : "\n");
        String rest = text.replace("\r\n", "");
        if (rest.indexOf('\r') >= 0 || rest.indexOf('\n') >= 0)
            throw new IOException("El archivo mezcla saltos de línea o contiene retornos aislados.");
        return new Page(text.replace("\r\n", "\n"), bom, "\r\n");
    }

    static void write(Path root, Path input, Page original, Page edited) throws IOException {
        Path file = checked(root, input);
        ByteBuffer buffer = edited.encode();
        Path temp = Files.createTempFile(file.getParent(), ".bloodcode-", ".tmp");
        try {
            try (var channel = FileChannel.open(temp, java.nio.file.StandardOpenOption.WRITE, NOFOLLOW_LINKS)) {
                while (buffer.hasRemaining()) channel.write(buffer);
                channel.force(true);
            }
            checked(root, file);
            if (original == null) {
                // ATOMIC_MOVE may replace an existing file even without REPLACE_EXISTING.
                // A hard link publishes the complete new file only if the name is free.
                Files.createLink(file, temp);
                return;
            }
            if (!original.sameBytes(read(root, file)))
                throw new IOException("El archivo cambió en disco. Recarga o guarda una copia.");
            if (!Files.isWritable(file)) throw new IOException("Archivo de solo lectura.");
            if (file.getFileSystem().supportedFileAttributeViews().contains("unix")
                    && (int) Files.getAttribute(file, "unix:nlink", NOFOLLOW_LINKS) != 1)
                throw new IOException("El archivo tiene enlaces físicos. Guarda una copia.");
            var posix = Files.getFileAttributeView(file, PosixFileAttributeView.class, NOFOLLOW_LINKS);
            if (posix != null) {
                var permissions = posix.readAttributes().permissions();
                if (!permissions.contains(PosixFilePermission.OWNER_WRITE)
                        && !permissions.contains(PosixFilePermission.GROUP_WRITE)
                        && !permissions.contains(PosixFilePermission.OTHERS_WRITE))
                    throw new IOException("Archivo de solo lectura.");
                Files.setPosixFilePermissions(temp, permissions);
            }
            Files.move(temp, file, ATOMIC_MOVE, REPLACE_EXISTING);
        } finally {
            Files.deleteIfExists(temp);
        }
    }

    private static String language(Path path) {
        String name = path.getFileName().toString().toLowerCase(Locale.ROOT);
        return switch (name.substring(name.lastIndexOf('.') + 1)) {
            case "java" -> SYNTAX_STYLE_JAVA;
            case "js", "mjs", "cjs", "jsx" -> SYNTAX_STYLE_JAVASCRIPT;
            case "ts", "tsx" -> SYNTAX_STYLE_TYPESCRIPT;
            case "py", "pyw" -> SYNTAX_STYLE_PYTHON;
            case "go" -> SYNTAX_STYLE_GO;
            case "rs", "blood" -> SYNTAX_STYLE_RUST;
            case "c", "h" -> SYNTAX_STYLE_C;
            case "cc", "cpp", "hpp" -> SYNTAX_STYLE_CPLUSPLUS;
            case "cs" -> SYNTAX_STYLE_CSHARP;
            case "html", "htm" -> SYNTAX_STYLE_HTML;
            case "css" -> SYNTAX_STYLE_CSS;
            case "json" -> SYNTAX_STYLE_JSON;
            case "md", "markdown" -> SYNTAX_STYLE_MARKDOWN;
            case "sh", "bash", "zsh" -> SYNTAX_STYLE_UNIX_SHELL;
            case "bat", "cmd" -> SYNTAX_STYLE_WINDOWS_BATCH;
            case "xml", "svg" -> SYNTAX_STYLE_XML;
            case "yaml", "yml" -> SYNTAX_STYLE_YAML;
            case "rb" -> SYNTAX_STYLE_RUBY;
            case "sql" -> SYNTAX_STYLE_SQL;
            case "php" -> SYNTAX_STYLE_PHP;
            case "dockerfile" -> SYNTAX_STYLE_DOCKERFILE;
            default -> SYNTAX_STYLE_NONE;
        };
    }

    private final class Tab {
        final Path file;
        final RSyntaxTextArea area = new RSyntaxTextArea();
        final RTextScrollPane pane = new RTextScrollPane(area);
        Page original;
        boolean edited;
        boolean external;

        Tab(Path file, Page page) throws IOException {
            this.file = file;
            try (var stream = Theme.class.getResourceAsStream("themes/dark.xml")) {
                var theme = Theme.load(stream, new Font(Font.MONOSPACED, Font.PLAIN, 15));
                theme.bgColor = theme.gutterBackgroundColor = CANVAS;
                theme.currentLineHighlight = new Color(0x1B1F29);
                theme.gutterBorderColor = new Color(0x303646);
                theme.currentLineNumberColor = new Color(0x7EDAC2);
                theme.caretColor = new Color(0xF05A72);
                theme.apply(area);
            }
            area.setMargin(new Insets(8, 10, 8, 10));
            area.setTabSize(4);
            area.setHyperlinksEnabled(false);
            area.setClearWhitespaceLinesEnabled(false);
            // Leave accelerators with the window, including undo/redo so the dirty marker follows.
            for (String shortcut : new String[]{"ctrl P", "ctrl N", "ctrl F", "ctrl G",
                    "ctrl Z", "ctrl Y", "ctrl L", "ctrl ENTER"})
                area.getInputMap().put(KeyStroke.getKeyStroke(shortcut), "none");
            load(page);
            area.getDocument().addDocumentListener(new DocumentListener() {
                public void changedUpdate(DocumentEvent e) {}
                public void insertUpdate(DocumentEvent e) { changed(); }
                public void removeUpdate(DocumentEvent e) { changed(); }
                private void changed() {
                    if (!edited) {
                        edited = true;
                        title();
                    }
                }
            });
        }

        void load(Page page) {
            original = page;
            String text = page == null ? "" : page.text();
            area.setSyntaxEditingStyle(text.length() <= 524288 ? language(file) : SYNTAX_STYLE_NONE);
            area.setText(text);
            area.setCaretPosition(0);
            area.discardAllEdits();
            external = false;
            edited = page == null;
            title();
        }

        boolean dirty() {
            return original == null || (edited && !original.text().equals(area.getText()));
        }

        void title() {
            int index = tabs.indexOfComponent(pane);
            if (index < 0) return;
            String name = file.getFileName().toString();
            // A path must never be interpreted as Swing HTML.
            if (name.startsWith("<")) name = "./" + name;
            tabs.setTitleAt(index, (edited ? "● " : "") + (external ? "! " : "") + name);
            tabs.setToolTipTextAt(index, (external ? "Cambio en disco · " : "Archivo · ") + root.relativize(file));
        }
    }

    private Tab tabAt(int index) {
        if (index < 0) return null;
        for (Tab tab : documents.values()) if (tabs.getComponentAt(index) == tab.pane) return tab;
        return null;
    }

    private Tab current() { return tabAt(tabs.getSelectedIndex()); }

    public String focusedPath() {
        return current() == null ? "" : root.relativize(current().file).toString();
    }

    public String selectedText() {
        return current() == null ? "" : Objects.toString(current().area.getSelectedText(), "");
    }

    public boolean hasDirty() { return documents.values().stream().anyMatch(Tab::dirty); }

    public void open(Path file) { showFile(file, false); }

    private void showFile(Path input, boolean fresh) {
        try {
            Path path = checked(root, input);
            Tab tab = documents.get(path);
            if (tab == null) {
                if (fresh && Files.exists(path, NOFOLLOW_LINKS)) throw new FileAlreadyExistsException(path.toString());
                tab = new Tab(path, fresh ? null : read(root, path));
                documents.put(path, tab);
                tabs.addTab("", tab.pane);
                tab.title();
            }
            pages.show(content, "documents");
            tabs.setSelectedComponent(tab.pane);
            tab.area.requestFocusInWindow();
        } catch (IOException | UnsupportedOperationException e) {
            error(e);
        }
    }

    // JOptionPane splits strings at newlines and creates an HTML-capable JLabel
    // for each line. An exception may contain an untrusted path with line breaks.
    static JLabel plainMessage(String text) {
        var label = new JLabel();
        label.putClientProperty("html.disable", true);
        label.setText(text.replace("\n", "\\n").replace("\r", "\\r"));
        return label;
    }

    private void error(Exception e) {
        String detail = switch (e) {
            case FileAlreadyExistsException ignored -> "El nombre ya está ocupado.";
            case java.nio.charset.CharacterCodingException ignored -> "Se requiere texto UTF-8 válido.";
            default -> e.getMessage();
        };
        JOptionPane.showMessageDialog(this, plainMessage("No se completó la operación. " + detail),
                "BloodCode", JOptionPane.ERROR_MESSAGE);
    }

    private Path newPath() throws IOException {
        String name = JOptionPane.showInputDialog(this, "Ruta relativa en una carpeta existente del proyecto");
        if (name == null || name.isBlank()) return null;
        Path path = Path.of(name.strip());
        if (path.getRoot() != null) throw new IOException("Usa una ruta relativa.");
        path = checked(root, path);
        if (documents.containsKey(path) || Files.exists(path, NOFOLLOW_LINKS))
            throw new FileAlreadyExistsException(path.toString());
        return path;
    }

    public void create() {
        try {
            Path file = newPath();
            if (file != null) showFile(file, true);
        } catch (IOException | InvalidPathException e) {
            error(e);
        }
    }

    public void saveCopy() {
        Tab tab = current();
        if (tab == null) return;
        try {
            Path file = newPath();
            if (file == null) return;
            write(root, file, null, editedPage(tab));
            open(file);
        } catch (IOException | InvalidPathException | UnsupportedOperationException e) {
            error(e);
        }
    }

    private Page editedPage(Tab tab) {
        Page page = tab.original;
        return new Page(tab.area.getText(), page != null && page.bom(),
                page == null ? System.lineSeparator() : page.eol());
    }

    public boolean save() { return current() != null && save(current()); }

    private boolean save(Tab tab) {
        if (!tab.dirty()) {
            tab.edited = false;
            tab.title();
            return true;
        }
        try {
            Page next = editedPage(tab);
            write(root, tab.file, tab.original, next);
            tab.original = next;
            tab.edited = tab.external = false;
            tab.title();
            status.accept("Guardado · " + root.relativize(tab.file));
            return true;
        } catch (IOException | UnsupportedOperationException e) {
            error(e);
            return false;
        }
    }

    public void refreshChanges() {
        int changes = 0;
        for (Tab tab : documents.values()) {
            try {
                tab.external = tab.original == null ? Files.exists(tab.file, NOFOLLOW_LINKS)
                        : !tab.original.sameBytes(read(root, tab.file));
            } catch (IOException | UnsupportedOperationException e) {
                tab.external = true;
            }
            if (tab.external) changes++;
            tab.title();
        }
        if (changes != 0) status.accept("Cambios en disco · " + changes + " pestañas marcadas con !");
    }

    public void reload() {
        Tab tab = current();
        if (tab == null) return;
        if (tab.dirty() && JOptionPane.showConfirmDialog(this, "¿Descartar los cambios locales y recargar?",
                "Recargar", JOptionPane.OK_CANCEL_OPTION) != JOptionPane.OK_OPTION) return;
        try {
            tab.load(read(root, tab.file));
        } catch (IOException | UnsupportedOperationException e) {
            error(e);
        }
    }

    private boolean confirmClose(Tab tab) {
        if (!tab.dirty()) return true;
        tabs.setSelectedComponent(tab.pane);
        int answer = JOptionPane.showOptionDialog(this,
                plainMessage("¿Guardar los cambios de " + root.relativize(tab.file) + "?"),
                "Cerrar archivo", JOptionPane.DEFAULT_OPTION, JOptionPane.WARNING_MESSAGE, null,
                new Object[]{"Guardar", "Descartar", "Cancelar"}, "Cancelar");
        return answer == 1 || (answer == 0 && save(tab));
    }

    private void close(Tab tab) {
        if (tab == null || !confirmClose(tab)) return;
        documents.remove(tab.file);
        tabs.remove(tab.pane);
        if (documents.isEmpty()) {
            hideSearch();
            pages.show(content, "welcome");
        }
    }

    public void closeCurrent() { close(current()); }

    public boolean closeAll() {
        // Keep all tabs, including earlier "discard" choices, if any later prompt is canceled.
        for (Tab tab : documents.values()) if (!confirmClose(tab)) return false;
        documents.clear();
        tabs.removeAll();
        hideSearch();
        pages.show(content, "welcome");
        return true;
    }

    public void undo() { history(true); }
    public void redo() { history(false); }

    private void history(boolean undo) {
        Tab tab = current();
        if (tab == null) return;
        if (undo && tab.area.canUndo()) tab.area.undoLastAction();
        if (!undo && tab.area.canRedo()) tab.area.redoLastAction();
        tab.edited = tab.dirty();
        tab.title();
    }

    private static JButton button(String label, Runnable action) {
        var button = new JButton(label);
        button.addActionListener(e -> action.run());
        return button;
    }

    private void setupSearch() {
        search.setBorder(BorderFactory.createEmptyBorder(5, 8, 5, 8));
        var first = new JPanel(new BorderLayout(4, 0));
        var second = new JPanel(new BorderLayout(4, 0));
        matchCase.setToolTipText("Distinguir mayúsculas y minúsculas");
        query.putClientProperty("JTextField.placeholderText", "Buscar texto");
        query.getAccessibleContext().setAccessibleName("Buscar texto");
        query.addActionListener(e -> findNext());
        first.add(matchCase, BorderLayout.WEST);
        first.add(query);
        first.add(button("Siguiente", this::findNext), BorderLayout.EAST);
        replacement.putClientProperty("JTextField.placeholderText", "Reemplazar por");
        replacement.getAccessibleContext().setAccessibleName("Reemplazar por");
        replacement.addActionListener(e -> search(true));
        second.add(replacement);
        second.add(button("Reemplazar", () -> search(true)), BorderLayout.EAST);
        var body = new JPanel(new GridLayout(2, 1, 0, 4));
        body.add(first);
        body.add(second);
        search.add(body);
        search.add(button("Cerrar", this::hideSearch), BorderLayout.EAST);
        search.registerKeyboardAction(e -> hideSearch(), KeyStroke.getKeyStroke("ESCAPE"), WHEN_ANCESTOR_OF_FOCUSED_COMPONENT);
        search.setVisible(false);
        add(search, BorderLayout.NORTH);
    }

    private void hideSearch() {
        search.setVisible(false);
        if (current() != null) current().area.requestFocusInWindow();
    }

    public void find() {
        if (current() == null) return;
        String text = selectedText();
        if (!text.isEmpty() && text.length() < 2048 && !text.contains("\n")) query.setText(text);
        search.setVisible(true);
        query.requestFocusInWindow();
        query.selectAll();
    }

    public void findNext() { search(false); }

    private void search(boolean replace) {
        if (current() == null) return;
        if (query.getText().isEmpty()) {
            find();
            return;
        }
        var context = new SearchContext(query.getText(), matchCase.isSelected());
        context.setReplaceWith(replacement.getText());
        context.setSearchWrap(true);
        context.setMarkAll(false);
        var area = current().area;
        var result = replace ? SearchEngine.replace(area, context) : SearchEngine.find(area, context);
        if (!result.wasFound()) status.accept("Sin coincidencias");
    }

    public void goToLine() {
        if (current() == null) return;
        var area = current().area;
        String input = JOptionPane.showInputDialog(this, "Número de línea (1–" + area.getLineCount() + ")");
        if (input == null) return;
        try {
            area.setCaretPosition(area.getLineStartOffset(Integer.parseInt(input.strip()) - 1));
            area.requestFocusInWindow();
        } catch (NumberFormatException | BadLocationException e) {
            status.accept("Indica una línea del documento actual.");
        }
    }
}
