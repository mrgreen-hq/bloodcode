package bloodcode;

import com.google.gson.JsonParser;
import java.awt.Component;
import java.awt.Container;
import java.awt.GraphicsEnvironment;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.function.Predicate;
import javax.swing.*;
import org.fife.ui.rtextarea.RTextScrollPane;

/** Swing interaction with synthetic alerts, without invoking an agent or the clipboard. */
public final class CyberPanelTest {
    private static final String METADATA = "LOCAL_EVENT_CONTEXT";
    private static final String ALERTS = """
            [{"rule":{"level":8},"source":"LOCAL_EVENT_CONTEXT"},
             {"rule":{"level":15},"message":"Never forward this text"}]""";

    private CyberPanelTest() {}

    public static void main(String[] args) throws Exception {
        if (!CyberPanelTest.class.desiredAssertionStatus()) throw new AssertionError("Run with -ea");
        if (GraphicsEnvironment.isHeadless()) {
            System.out.println("CyberPanelTest needs a display (use xvfb-run on Linux)");
            return;
        }
        Path root = Files.createTempDirectory("bloodcode-cyber-").toRealPath();
        try {
            Files.writeString(root.resolve("alerts.json"), ALERTS);
            Files.writeString(root.resolve(".env.example"), ALERTS);
            SwingUtilities.invokeAndWait(() -> {
                BloodCode.theme();
                var app = new BloodCode(root);
                try {
                    check(app, root);
                } finally {
                    app.frame.dispose();
                }
            });
        } finally {
            Files.deleteIfExists(root.resolve("alerts.json"));
            Files.deleteIfExists(root.resolve(".env.example"));
            Files.delete(root);
        }
        System.out.println("CyberPanelTest OK (Swing)");
    }

    private static Component find(Container root, Predicate<Component> predicate) {
        for (Component child : root.getComponents()) {
            if (predicate.test(child)) return child;
            if (child instanceof Container nested) {
                Component match = find(nested, predicate);
                if (match != null) return match;
            }
        }
        return null;
    }

    private static JButton button(Container parent, String name) {
        return (JButton) find(parent, c -> c instanceof JButton b && name.equals(b.getText()));
    }

    private static Component field(Container parent, String name) {
        return find(parent, c -> (c instanceof JComboBox<?> || c instanceof javax.swing.text.JTextComponent)
                && name.equals(c.getAccessibleContext().getAccessibleName()));
    }

    private static boolean displays(Container parent, String value) {
        return find(parent, c -> c instanceof JLabel l && l.getText() != null && l.getText().contains(value)
                || c instanceof JTextArea text && text.getText().contains(value)) != null;
    }

    private static JTextArea selection(BloodCode app) {
        var pages = (JTabbedPane) find(app.tabs, c -> c instanceof JTabbedPane);
        var text = ((RTextScrollPane) pages.getSelectedComponent()).getTextArea();
        text.selectAll();
        return text;
    }

    private static void check(BloodCode app, Path root) {
        var menu = app.frame.getJMenuBar().getMenu(2);
        boolean found = false;
        for (Component item : menu.getMenuComponents()) {
            if (item instanceof JMenuItem entry && entry.getText().equals("MrGreen Cyber…")) {
                found = KeyStroke.getKeyStroke("ctrl alt U").equals(entry.getAccelerator());
            }
        }
        assert found && button(app.agents, "MrGreen Cyber…") != null;
        var task = (JTextArea) find(app.agents, c -> "task".equals(c.getName()));
        var provider = (JComboBox<?>) find(app.agents, c -> c instanceof JComboBox<?> b
                && b.getItemCount() > 0 && b.getItemAt(0).toString().contains("API directa"));
        provider.setSelectedItem("Claude Code");
        var model = (JComboBox<?>) find(app.agents, c -> c instanceof JComboBox<?> b
                && b.getItemCount() > 0 && AgentClient.LITE.equals(b.getItemAt(0)));
        model.setSelectedItem("mrgreen/reason");
        var edit = (JCheckBox) find(app.agents, c -> c instanceof JCheckBox b && b.getText().equals("Permitir edición"));
        var attach = (JCheckBox) find(app.agents, c -> c instanceof JCheckBox b && b.getText().equals("Adjuntar selección"));
        edit.setSelected(true);
        attach.setSelected(true);
        task.setText("Borrador previo");

        app.tabs.open(root.resolve("alerts.json"));
        JTextArea text = selection(app);
        var replace = new AtomicBoolean();
        var prompts = new AtomicInteger();
        var reads = new AtomicInteger();
        var panel = new CyberPanel(() -> {
            reads.incrementAndGet();
            return app.agents.cyberSelection();
        }, "Claude Code", false, draft -> app.agents.useCyberDraft(draft, () -> {
            prompts.incrementAndGet();
            return replace.get();
        }));
        var preview = (JTextArea) field(panel, "Vista previa del borrador");
        var skill = (JComboBox<?>) field(panel, "Tarea defensiva");
        var platform = (JComboBox<?>) field(panel, "Plataforma");
        var reference = (JTextField) field(panel, "Caso opcional");
        var read = button(panel, "Resumir selección");
        var use = button(panel, "Usar como borrador");
        assert !preview.isEditable() && preview.getText().equals(CyberTools.draft("triage", "", "wazuh", ""));
        assert !displays(panel, "Total 2") && displays(panel, "CLI puede leer");
        assert prompts.get() == 0 && !app.agents.running();

        for (String invalid : List.of(" bad", "_id", "a".repeat(41), "INC/11", "ghp_" + "demo".repeat(4))) {
            reference.setText(invalid);
            assert !use.isEnabled() && !read.isEnabled() && preview.getText().isEmpty();
        }
        reference.setText("INC_22-A");
        assert reads.get() == 0;
        read.doClick(0);
        assert reads.get() == 1;
        assert preview.getText().equals(CyberTools.draft("triage", "INC_22-A", "wazuh", ALERTS));
        assert displays(panel, "Total 2") && !displays(panel, METADATA) && !displays(panel, "alerts.json");
        use.doClick(0);
        assert prompts.get() == 1 && task.getText().equals("Borrador previo");
        assert edit.isSelected() && attach.isSelected();
        replace.set(true);
        use.doClick(0);
        assert prompts.get() == 2 && task.getText().equals(preview.getText());
        assert !edit.isSelected() && !attach.isSelected() && !app.agents.running();
        assert provider.getSelectedItem().equals("Claude Code") && model.getSelectedItem().equals("mrgreen/reason");
        assert !app.tabs.hasDirty() && text.getText().equals(ALERTS);

        // A model/provider change and ordinary edits must not restore permissions.
        JButton leave = button(app.agents, "Salir de Cyber");
        assert leave.isVisible() && !edit.isEnabled() && !attach.isEnabled();
        provider.setSelectedItem("Codex");
        task.selectAll();
        task.replaceSelection("Revisión defensiva.");
        task.append("\nContexto adicional.");
        assert !edit.isEnabled() && !attach.isEnabled();
        assert app.agents.safetyReport().contains("Desactivado por Cyber");
        // Even a programmatically toggled disabled checkbox fails closed.
        for (JCheckBox option : List.of(attach, edit)) {
            option.setSelected(true);
            String report = app.agents.safetyReport();
            assert report.contains("Envío bloqueado") && report.contains("Salir de Cyber");
            assert !report.contains(METADATA) && !app.agents.running();
            option.setSelected(false);
        }
        leave.doClick(0);
        assert !leave.isVisible() && edit.isEnabled() && attach.isEnabled();
        assert !edit.isSelected() && !attach.isSelected() && task.getText().contains("Contexto adicional");
        reference.setText("INC-24");
        assert !displays(panel, "Total 2") && reads.get() == 1;
        read.doClick(0);
        skill.setSelectedIndex(1);
        assert preview.getText().equals(CyberTools.draft("timeline", "INC-24", "wazuh", ""));
        read.doClick(0);
        platform.setSelectedIndex(1);
        assert !displays(panel, "Total 2") && displays(panel, "hits.hits");
        text.setText("{\"hits\":{\"hits\":[{\"_source\":{\"kibana.alert.severity\":\"high\"}}]}}");
        text.selectAll();
        read.doClick(0);
        assert displays(panel, "Alta 1");
        skill.setSelectedIndex(2);
        platform.setSelectedIndex(2);
        assert !displays(panel, "Alta 1") && displays(panel, "value");
        text.setText("{\"value\":[{\"properties\":{\"severity\":\"low\"}}]}");
        text.selectAll();
        read.doClick(0);
        assert preview.getText().equals(CyberTools.draft("remediation", "INC-24", "sentinel", text.getText()));

        for (String bad : List.of(METADATA, "{\"severity\":\"high\",\"token\":\"" + METADATA + "\"}", " ".repeat(96_001))) {
            text.setText(bad);
            text.selectAll();
            read.doClick(0);
            assert !use.isEnabled() && preview.getText().isEmpty() && !displays(panel, METADATA);
        }
        platform.setSelectedIndex(0);
        app.tabs.open(root.resolve(".env.example"));
        selection(app);
        read.doClick(0);
        assert !use.isEnabled() && !displays(panel, ".env") && !displays(panel, METADATA);
        button(panel, "Guía sin alertas").doClick(0);
        assert use.isEnabled() && preview.getText().equals(CyberTools.draft("remediation", "INC-24", "wazuh", ""));
        task.setText("");
        use.doClick(0);
        assert prompts.get() == 2 && task.getText().equals(preview.getText()) && !app.agents.running();
        assert leave.isVisible() && !edit.isEnabled() && !attach.isEnabled();
        task.setText("");
        assert !leave.isVisible() && edit.isEnabled() && attach.isEnabled();
        assert !edit.isSelected() && !attach.isSelected();

        var pages = (JTabbedPane) find(panel, c -> c instanceof JTabbedPane);
        var config = (JTextArea) field(panel, "Configuración de MrGreen Cyber para MCP");
        assert config.getText().isEmpty();
        pages.setSelectedIndex(1);
        assert !config.isEditable() && button(panel, "Copiar configuración").isEnabled();
        assert JsonParser.parseString(config.getText()).equals(JsonParser.parseString(CyberMcp.config()));
        assert config.getText().contains("--cyber-mcp") && !config.getText().contains("INC-24");
        assert !app.agents.running() && !displays(panel, METADATA);
    }
}
