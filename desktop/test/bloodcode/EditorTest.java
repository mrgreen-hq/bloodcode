package bloodcode;

import java.awt.Component;
import java.awt.Container;
import java.awt.GraphicsEnvironment;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.attribute.PosixFilePermissions;
import java.util.Comparator;
import java.util.List;
import javax.swing.JLabel;
import javax.swing.JList;
import javax.swing.JTabbedPane;
import javax.swing.JTree;
import javax.swing.SwingUtilities;
import javax.swing.plaf.basic.BasicHTML;

import bloodcode.EditorTabs.Page;
import com.formdev.flatlaf.FlatDarkLaf;
import org.fife.ui.rsyntaxtextarea.RSyntaxTextArea;
import org.fife.ui.rtextarea.RTextScrollPane;

public final class EditorTest {
    private EditorTest() {}

    @FunctionalInterface
    private interface Operation { void run() throws IOException; }

    private static void rejects(Operation operation) throws IOException {
        try {
            operation.run();
            throw new AssertionError("Operation should have failed");
        } catch (IOException expected) {
            // Check the final state independently after each refused edit.
        }
    }

    private static void roundTrip(Path root) throws IOException {
        Path file = root.resolve("prueba uno.txt");
        String original = "\uFEFFUno\r\nÁrbol 🌱\r\n";
        Files.writeString(file, original);
        Page page = EditorTabs.read(root, file);
        assert page.bom() && page.eol().equals("\r\n");
        assert page.text().equals("Uno\nÁrbol 🌱\n");
        EditorTabs.write(root, file, page, page);
        assert Files.readString(file).equals(original);
        Page edited = new Page(page.text() + "Tres", page.bom(), page.eol());
        Files.writeString(file, page.text());
        rejects(() -> EditorTabs.write(root, file, page, edited));
        assert Files.readString(file).equals(page.text());
        assert !EditorTabs.read(root, file).bom();
        Files.writeString(file, original);
        EditorTabs.write(root, file, page, edited);
        assert Files.readString(file).equals(original + "Tres");
        rejects(() -> EditorTabs.write(root, file, null, page));
        assert Files.readString(file).equals(original + "Tres");
        Files.delete(file);
        rejects(() -> EditorTabs.write(root, file, edited, page));
        assert Files.notExists(file);
        EditorTabs.write(root, file, null, page);
        assert Files.readString(file).equals(original);
        var singleLine = new Page("una línea", true, "\r\n");
        EditorTabs.write(root, file, page, singleLine);
        EditorTabs.write(root, file, singleLine, page);
        assert Files.readString(file).equals(original);
        if (file.getFileSystem().supportedFileAttributeViews().contains("posix")) {
            var permissions = PosixFilePermissions.fromString("rwxr-x---");
            Files.setPosixFilePermissions(file, permissions);
            EditorTabs.write(root, file, page, page);
            assert Files.getPosixFilePermissions(file).equals(permissions);
            Files.setPosixFilePermissions(file, PosixFilePermissions.fromString("r--r-----"));
            rejects(() -> EditorTabs.write(root, file, page, edited));
            assert Files.readString(file).equals(original);
            Files.setPosixFilePermissions(file, permissions);
        }
    }

    private static void fileLimits(Path root) throws IOException {
        Path input = root.resolve("invalid.txt");
        for (String value : List.of("a\rb", "a\r\nb\n", "a\0b")) {
            Files.writeString(input, value);
            rejects(() -> EditorTabs.read(root, input));
        }
        Files.write(input, new byte[]{(byte) 0xC3, 0x28});
        rejects(() -> EditorTabs.read(root, input));
        String text = "x".repeat(8 * 1024 * 1024);
        Files.writeString(input, text);
        var page = EditorTabs.read(root, input);
        assert page.text().equals(text);
        rejects(() -> EditorTabs.write(root, input, page, new Page(text, true, "\n")));
        rejects(() -> EditorTabs.write(root, input, page, new Page("\uD800", false, "\n")));
        assert Files.readString(input).equals(text);
        Files.writeString(input, text + "x");
        rejects(() -> EditorTabs.read(root, input));
        try (var listing = Files.list(root)) {
            assert listing.noneMatch(p -> p.getFileName().toString().startsWith(".bloodcode-"));
        }
    }

    private static void projectBoundary(Path root, Path outside) throws IOException {
        Page page = new Page("local", false, "\n");
        Files.writeString(outside, "external");
        rejects(() -> EditorTabs.write(root, outside, null, page));
        rejects(() -> EditorTabs.read(root, root.relativize(outside)));
        rejects(() -> EditorTabs.read(root, root));
        rejects(() -> EditorTabs.read(root, Path.of("missing", "file")));
        // Symlink creation may require an administrator on Windows.
        if (root.getFileSystem().supportedFileAttributeViews().contains("unix")) {
            Path link = Files.createSymbolicLink(root.resolve("link"), outside);
            Path folder = Files.createSymbolicLink(root.resolve("folder"), outside.getParent());
            Path physical = Files.createLink(root.resolve("physical"), outside);
            rejects(() -> EditorTabs.read(root, link));
            rejects(() -> EditorTabs.read(root, folder.resolve(outside.getFileName())));
            rejects(() -> EditorTabs.write(root, folder.resolve("new.txt"), null, page));
            rejects(() -> EditorTabs.write(root, link, EditorTabs.read(root, physical), page));
            rejects(() -> EditorTabs.write(root, physical, EditorTabs.read(root, physical), page));
            Files.delete(physical);
        }
        assert Files.readString(outside).equals("external");
        Files.writeString(root.resolve(".hidden"), "skip");
        Files.createDirectories(root.resolve("node_modules"));
        Files.writeString(root.resolve("node_modules/skip"), "skip");
        Path src = Files.createDirectories(root.resolve("src"));
        Files.writeString(src.resolve("hello.java"), "class Hello {}");
        var index = ProjectFiles.scan(root, () -> false);
        assert index.files().equals(List.of(Path.of("src", "hello.java"))) : index.files();
        assert index.nodes().getLeafCount() == 1;
        assert ProjectFiles.scan(root, () -> true).partial();
    }

    private static <T extends Component> T find(Container parent, Class<T> type) {
        for (Component component : parent.getComponents()) {
            if (type.isInstance(component)) return type.cast(component);
            if (component instanceof Container nested) {
                T found = find(nested, type);
                if (found != null) return found;
            }
        }
        return null;
    }

    private static void literalNames(Path root) throws IOException {
        String fileName = "<HtMl>literal";
        var dialog = EditorTabs.plainMessage(fileName + "\n<html>second");
        assert dialog.getClientProperty(BasicHTML.propertyKey) == null;
        assert dialog.getText().equals(fileName + "\\n<html>second");
        var explorer = new ProjectFiles(root, ignored -> {}, ignored -> {});
        var tree = find(explorer, JTree.class);
        var node = (JLabel) tree.getCellRenderer().getTreeCellRendererComponent(
                tree, fileName, false, false, true, 0, false);
        assert node.getText().equals(fileName) && node.getClientProperty(BasicHTML.propertyKey) == null;
        JList<?> results = find(explorer, JList.class);
        var item = (JLabel) results.getCellRenderer();
        item.setText(fileName);
        assert item.getClientProperty(BasicHTML.propertyKey) == null;
        if (root.getFileSystem().supportedFileAttributeViews().contains("unix")) {
            var status = new JLabel();
            var editor = new EditorTabs(root, status::setText);
            editor.open(Files.writeString(root.resolve(fileName), "literal"));
            var tabs = find(editor, JTabbedPane.class);
            assert !BasicHTML.isHTMLString(tabs.getTitleAt(0));
            assert !BasicHTML.isHTMLString(tabs.getToolTipTextAt(0));
            assert !BasicHTML.isHTMLString(status.getText());
            assert editor.focusedPath().equals(fileName);
            assert editor.closeAll();
        }
    }

    private static void ui(Path root) {
        try {
            FlatDarkLaf.setup();
            literalNames(root);
            var editor = new EditorTabs(root, text -> {});
            Path file = root.resolve("src/hello.java");
            editor.open(file);
            editor.open(file);
            JTabbedPane tabs = find(editor, JTabbedPane.class);
            assert tabs != null && tabs.getTabCount() == 1;
            assert editor.focusedPath().equals(root.relativize(file).toString());
            var scroll = (RTextScrollPane) tabs.getSelectedComponent();
            var area = (RSyntaxTextArea) scroll.getTextArea();
            area.select(6, 11);
            assert editor.selectedText().equals("Hello");
            area.append("\n");
            assert editor.hasDirty();
            editor.undo();
            assert !editor.hasDirty();
            editor.redo();
            assert editor.hasDirty();
            boolean saved = editor.save();
            assert saved && !editor.hasDirty();
            assert Files.readString(file).equals("class Hello {}" + System.lineSeparator());
            Files.writeString(file, "changed by another process");
            editor.refreshChanges();
            assert tabs.getTitleAt(0).startsWith("!");
            assert area.getText().equals("class Hello {}\n");
            editor.reload();
            assert area.getText().equals("changed by another process");
            Files.writeString(file, "\uFEFFuno\r\n");
            editor.reload();
            area.append("🙂\n");
            assert editor.save();
            assert Files.readString(file).equals("\uFEFFuno\r\n🙂\r\n");
            editor.closeCurrent();
            assert tabs.getTabCount() == 0 && editor.focusedPath().isEmpty();
        } catch (IOException e) {
            throw new AssertionError(e);
        }
    }

    public static void main(String[] args) throws Exception {
        if (!EditorTest.class.desiredAssertionStatus()) throw new AssertionError("Enable assertions with -ea");
        Path temp = Files.createTempDirectory("bloodcode-test-").toRealPath();
        try {
            Path root = Files.createDirectory(temp.resolve("project"));
            projectBoundary(root, temp.resolve("outside.txt"));
            roundTrip(root);
            fileLimits(root);
            if (!GraphicsEnvironment.isHeadless()) SwingUtilities.invokeAndWait(() -> ui(root));
            System.out.println("Editor tests passed" + (GraphicsEnvironment.isHeadless() ? " (disk)" : " (disk and Swing)"));
        } finally {
            try (var paths = Files.walk(temp)) {
                for (Path path : paths.sorted(Comparator.reverseOrder()).toList()) Files.delete(path);
            }
        }
    }
}
