package bloodcode;

import java.awt.BorderLayout;
import java.awt.CardLayout;
import java.awt.event.KeyAdapter;
import java.awt.event.KeyEvent;
import java.awt.event.MouseAdapter;
import java.awt.event.MouseEvent;
import java.io.IOException;
import java.nio.file.FileVisitResult;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.SimpleFileVisitor;
import java.nio.file.attribute.BasicFileAttributes;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.concurrent.ExecutionException;
import java.util.function.BooleanSupplier;
import java.util.function.Consumer;
import javax.swing.BorderFactory;
import javax.swing.DefaultListModel;
import javax.swing.JButton;
import javax.swing.JLabel;
import javax.swing.JList;
import javax.swing.JPanel;
import javax.swing.JScrollPane;
import javax.swing.JTextField;
import javax.swing.JTree;
import javax.swing.SwingWorker;
import javax.swing.event.DocumentEvent;
import javax.swing.event.DocumentListener;
import javax.swing.tree.DefaultMutableTreeNode;
import javax.swing.tree.DefaultTreeModel;

/** A bounded metadata index. Only an explicit open reads a document. */
@SuppressWarnings("serial") // Window state is never serialized.
public final class ProjectFiles extends JPanel {
    private static final Set<String> EXCLUDED = Set.of("node_modules", "target", "build",
            "dist", "vendor", "venv", "__pycache__", "DerivedData", "Pods");
    private final Path root;
    private final Consumer<Path> open;
    private final Consumer<String> status;
    private final JTextField filter = new JTextField();
    private final JTree tree = new JTree(new DefaultMutableTreeNode());
    private final DefaultListModel<Path> matches = new DefaultListModel<>();
    private final JList<Path> results = new JList<>(matches);
    private final CardLayout modes = new CardLayout();
    private final JPanel center = new JPanel(modes);
    private final JLabel count = new JLabel();
    private List<Path> files = List.of();
    private SwingWorker<Index, Void> scanner;

    public ProjectFiles(Path root, Consumer<Path> open, Consumer<String> status) {
        super(new BorderLayout());
        this.root = root;
        this.open = open;
        this.status = status;
        var header = new JPanel(new BorderLayout(6, 7));
        header.setBorder(BorderFactory.createEmptyBorder(8, 10, 9, 10));
        header.add(new JLabel("EXPLORADOR"));
        var refresh = new JButton("↻");
        refresh.setToolTipText("Actualizar archivos");
        refresh.getAccessibleContext().setAccessibleName("Actualizar archivos");
        refresh.addActionListener(e -> refresh());
        header.add(refresh, BorderLayout.EAST);
        filter.putClientProperty("JTextField.placeholderText", "Buscar archivo   Ctrl+P");
        filter.putClientProperty("JTextField.showClearButton", true);
        filter.getAccessibleContext().setAccessibleName("Buscar archivo por nombre o ruta");
        filter.getDocument().addDocumentListener(new DocumentListener() {
            public void insertUpdate(DocumentEvent e) { search(); }
            public void removeUpdate(DocumentEvent e) { search(); }
            public void changedUpdate(DocumentEvent e) { search(); }
        });
        filter.addActionListener(e -> openMatch());
        header.add(filter, BorderLayout.SOUTH);
        add(header, BorderLayout.NORTH);

        tree.setRootVisible(false);
        tree.setShowsRootHandles(true);
        tree.setRowHeight(24);
        tree.getAccessibleContext().setAccessibleName("Archivos del proyecto");
        results.setFixedCellHeight(24);
        results.getAccessibleContext().setAccessibleName("Resultados de búsqueda de archivos");
        var renderer = new javax.swing.DefaultListCellRenderer();
        renderer.putClientProperty("html.disable", true);
        results.setCellRenderer(renderer);
        var treeRenderer = new javax.swing.tree.DefaultTreeCellRenderer();
        treeRenderer.putClientProperty("html.disable", true);
        tree.setCellRenderer(treeRenderer);
        tree.addMouseListener(new MouseAdapter() {
            public void mouseClicked(MouseEvent e) {
                if (e.getClickCount() == 2 && tree.getPathForLocation(e.getX(), e.getY()) != null) openNode();
            }
        });
        results.addMouseListener(new MouseAdapter() {
            public void mouseClicked(MouseEvent e) {
                if (results.isSelectionEmpty()) return;
                var bounds = results.getCellBounds(results.getSelectedIndex(), results.getSelectedIndex());
                if (e.getClickCount() == 2 && bounds != null && bounds.contains(e.getPoint())) openMatch();
            }
        });
        var keys = new KeyAdapter() {
            public void keyPressed(KeyEvent e) {
                if (e.getKeyCode() == KeyEvent.VK_ENTER) {
                    if (e.getSource() == tree) openNode();
                    else openMatch();
                    e.consume();
                }
            }
        };
        results.addKeyListener(keys);
        tree.addKeyListener(keys);
        center.add(new JScrollPane(tree), "tree");
        center.add(new JScrollPane(results), "results");
        add(center);
        count.setBorder(BorderFactory.createEmptyBorder(7, 10, 7, 10));
        add(count, BorderLayout.SOUTH);
        refresh();
    }

    public void focusFilter() {
        filter.requestFocusInWindow();
        filter.selectAll();
    }

    private void openMatch() {
        if (results.getSelectedValue() != null) open.accept(root.resolve(results.getSelectedValue()));
    }

    private void openNode() {
        if (tree.getLastSelectedPathComponent() instanceof DefaultMutableTreeNode node
                && node.getUserObject() instanceof Entry entry && node.isLeaf()) {
            open.accept(root.resolve(entry.relative()));
        }
    }

    private void search() {
        String needle = filter.getText().strip().toLowerCase(Locale.ROOT);
        matches.clear();
        modes.show(center, needle.isEmpty() ? "tree" : "results");
        if (needle.isEmpty()) return;
        for (Path path : files) {
            if (path.toString().toLowerCase(Locale.ROOT).contains(needle)) matches.addElement(path);
            if (matches.size() == 300) break;
        }
        if (!matches.isEmpty()) results.setSelectedIndex(0);
    }

    public void refresh() {
        if (scanner != null) scanner.cancel(true);
        count.setText("Leyendo proyecto…");
        scanner = new SwingWorker<>() {
            protected Index doInBackground() throws IOException {
                return scan(root, this::isCancelled);
            }

            protected void done() {
                if (isCancelled() || scanner != this) return;
                try {
                    Index index = get();
                    files = index.files();
                    tree.setModel(new DefaultTreeModel(index.nodes()));
                    count.setText(files.size() + " archivos" + (index.partial() ? " · índice parcial" : ""));
                    search();
                } catch (ExecutionException e) {
                    count.setText("No se pudo leer el proyecto");
                    status.accept("Comprueba la carpeta y sus permisos.");
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                }
            }
        };
        scanner.execute();
    }

    private record Entry(Path relative) {
        @Override public String toString() { return relative.getFileName().toString(); }
    }

    record Index(List<Path> files, DefaultMutableTreeNode nodes, boolean partial) {}

    static Index scan(Path root, BooleanSupplier cancelled) throws IOException {
        if (!Files.isDirectory(root, java.nio.file.LinkOption.NOFOLLOW_LINKS))
            throw new IOException("La carpeta no está disponible.");
        var files = new ArrayList<Path>();
        class Visitor extends SimpleFileVisitor<Path> {
            int entries, folders;
            boolean partial;

            private FileVisitResult include(Path path, BasicFileAttributes attrs) {
                if (cancelled.getAsBoolean() || ++entries > 100_000 || files.size() >= 50_000) {
                    partial = true;
                    return FileVisitResult.TERMINATE;
                }
                String name = path.getFileName().toString();
                if (attrs.isOther() || attrs.isSymbolicLink() || name.startsWith(".")
                        || name.contains("\n") || name.contains("\r")) return FileVisitResult.SKIP_SUBTREE;
                try {
                    if (Files.isHidden(path)) return FileVisitResult.SKIP_SUBTREE;
                } catch (IOException e) {
                    partial = true;
                    return FileVisitResult.SKIP_SUBTREE;
                }
                return FileVisitResult.CONTINUE;
            }

            @Override public FileVisitResult preVisitDirectory(Path dir, BasicFileAttributes attrs) {
                if (dir.equals(root)) return FileVisitResult.CONTINUE;
                var result = include(dir, attrs);
                if (result != FileVisitResult.CONTINUE) return result;
                String name = dir.getFileName().toString();
                if (EXCLUDED.contains(name) || name.endsWith(".app") || name.endsWith(".framework")
                        || name.endsWith(".xcarchive") || name.endsWith(".dSYM")) return FileVisitResult.SKIP_SUBTREE;
                if (++folders <= 4096) return FileVisitResult.CONTINUE;
                partial = true;
                return FileVisitResult.SKIP_SUBTREE;
            }

            @Override public FileVisitResult visitFile(Path path, BasicFileAttributes attrs) {
                var result = include(path, attrs);
                if (result == FileVisitResult.CONTINUE && attrs.isRegularFile()) files.add(root.relativize(path));
                if (attrs.isDirectory()) partial = true; // The walk reached its depth limit.
                return result == FileVisitResult.TERMINATE ? result : FileVisitResult.CONTINUE;
            }

            @Override public FileVisitResult visitFileFailed(Path path, IOException e) throws IOException {
                if (path.equals(root)) throw e;
                partial = true;
                return FileVisitResult.CONTINUE;
            }
        }
        var visitor = new Visitor();
        Files.walkFileTree(root, Set.of(), 33, visitor);
        files.sort(null);
        var nodes = new DefaultMutableTreeNode();
        var folders = new HashMap<Path, DefaultMutableTreeNode>();
        for (Path path : files) {
            if (cancelled.getAsBoolean()) break;
            var parent = nodes;
            for (int depth = 1; depth < path.getNameCount(); depth++) {
                Path dir = path.subpath(0, depth);
                var child = folders.get(dir);
                if (child == null) {
                    child = new DefaultMutableTreeNode(new Entry(dir));
                    folders.put(dir, child);
                    parent.add(child);
                }
                parent = child;
            }
            parent.add(new DefaultMutableTreeNode(new Entry(path)));
        }
        return new Index(List.copyOf(files), nodes, visitor.partial);
    }
}
