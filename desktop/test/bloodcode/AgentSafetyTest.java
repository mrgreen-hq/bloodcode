package bloodcode;

import bloodcode.AgentClient.Draft;
import bloodcode.AgentClient.Provider;
import com.google.gson.Gson;
import java.awt.Component;
import java.awt.Container;
import java.awt.GraphicsEnvironment;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.List;
import java.util.function.Predicate;
import javax.swing.JCheckBox;
import javax.swing.JComboBox;
import javax.swing.JMenu;
import javax.swing.JMenuItem;
import javax.swing.JTabbedPane;
import javax.swing.JTextArea;
import javax.swing.KeyStroke;
import javax.swing.SwingUtilities;
import org.fife.ui.rtextarea.RTextScrollPane;

/** Entirely local. Markers and values are synthetic, the transport never connects. */
public final class AgentSafetyTest {
    private static final String VALUE = "fixture".repeat(3);
    private static final String SECRET = "ghp_" + VALUE;
    private static final String PRIVATE = "-----BEGIN " + "PRIVATE KEY-----";
    private static final String PROMPT = "Explica el tratamiento de datos.";

    private AgentSafetyTest() {}

    public static void main(String[] args) throws Exception {
        if (!AgentSafetyTest.class.desiredAssertionStatus()) throw new AssertionError("Run with -ea");
        markers();
        attachmentNames();
        beforeSend();
        responses();
        if (!GraphicsEnvironment.isHeadless()) testPanel();
        System.out.println("AgentSafetyTest OK" + (GraphicsEnvironment.isHeadless() ? " (headless)" : " (Swing)"));
    }

    private static void markers() {
        String token = "a-b_".repeat(4);
        for (int code : new int[] {0, 0x202a, 0x202b, 0x202c, 0x202d, 0x202e, 0x2066, 0x2067, 0x2068, 0x2069}) {
            assert AgentSafety.risk(SECRET + PRIVATE + (char) code).equals("control");
        }
        for (String label : List.of("", "RSA ", "ec ", "OpenSSH ", "Encrypted ", "DSA ")) {
            String header = "-----BEGIN " + label + "PRIVATE KEY-----";
            assert AgentSafety.risk(SECRET + "\n" + header).equals("private-key");
        }
        for (String prefix : List.of("sK-", "Ghp_", "github_PAT_", "xoxb-")) {
            assert AgentSafety.risk("prefix" + prefix + token).equals("credential");
            assert AgentSafety.risk(prefix + token.substring(1) + ".example").isEmpty();
        }
        for (String scheme : List.of("BEARER", "Basic")) {
            String header = "Authorization:\t" + scheme;
            assert AgentSafety.risk(header + " a€🍃?+-/=").equals("credential");
            assert AgentSafety.risk(header + " a€🍃?+-/\"").isEmpty();
            assert AgentSafety.risk(header + token).isEmpty();
            assert AgentSafety.risk(header + "\n" + token).isEmpty();
        }
        for (String field : List.of("api_key", "API-KEY", "ApiKey", "access_token",
                "CLIENT_SECRET", "Password", "token")) {
            assert AgentSafety.risk("{\"" + field + "\"\n:\t\"abcd+/=-._12\"}").equals("credential");
            assert AgentSafety.risk("export " + field + "='" + VALUE + "'").equals("credential");
            assert AgentSafety.risk(field + "=12345678901").isEmpty();
            assert AgentSafety.risk(field + " = \"$MY_ENVIRONMENT\"").isEmpty();
            for (String left : List.of("my", "-", "_", "3")) {
                assert AgentSafety.risk(left + field + "=" + VALUE).isEmpty();
            }
        }
        assert AgentSafety.risk("-----BEGIN PUBLIC KEY-----").isEmpty();
        assert AgentSafety.risk("Ejemplo 🍃\n\u2029\u2065\u206a").isEmpty();
        assert AgentSafety.risk("token" + " ".repeat(95_900) + "=" + VALUE).equals("credential");
    }

    private static void attachmentNames() {
        for (String name : List.of(".env", ".EnV.example", "src/.env.prod", ".npmrc", "C:\\db\\.NetRC",
                ".pypirc", "Credentials.json", "Id_rsa", "ID_ED25519", "demo.PEM", "x.p12", "x.Pfx",
                "src\\secret.Key", "cert.jks", "project/.sSh/sub/file", ".AWS\\config")) {
            assert AgentSafety.sensitiveAttachment(name);
        }
        for (String name : List.of("", ".environment", ".env.sample/file", "id_rsa.pub",
                "file.pem.md", ".ssh2/config", ".aws-cli/test", "src/key.py", "folder/credentials.json.bak")) {
            assert !AgentSafety.sensitiveAttachment(name);
        }
    }

    private static void beforeSend() throws Exception {
        AgentClient client = new AgentClient(request -> { throw new AssertionError("Unexpected transport"); });
        for (var provider : Provider.values()) {
            String model = provider == Provider.MRGREEN ? "mrgreen/code" : "";
            for (var draft : List.of(
                    new Draft(provider, model, PROMPT + SECRET, false, null),
                    new Draft(provider, model, PROMPT + "\n\nSelección de src/a\n" + PRIVATE, false, "src/a"),
                    new Draft(provider, model, PROMPT + "\u2067", false, null),
                    new Draft(provider, model, PROMPT, false, "src/.env.example"),
                    new Draft(provider, SECRET, PROMPT, false, null))) {
                assert !draft.problem().isEmpty();
                assert !draft.toString().contains(VALUE);
                char[] key = provider == Provider.MRGREEN ? "synthetic".toCharArray() : new char[0];
                try {
                    client.run(draft, key, null, null);
                    throw new AssertionError("Expected refusal before HTTP or CLI setup");
                } catch (IllegalArgumentException blocked) {
                    assert blocked.getMessage().equals(draft.problem());
                    assert !blocked.getMessage().contains(VALUE);
                    assert !blocked.getMessage().contains(".env");
                    assert Arrays.equals(key, new char[key.length]);
                }
            }
        }
        try {
            client.run(Provider.MRGREEN, AgentClient.LITE, SECRET, false, null, null, null);
            throw new AssertionError("Unattached prompt bypassed checks");
        } catch (IllegalArgumentException blocked) {
            assert !blocked.getMessage().contains(VALUE);
        }
    }

    private static void responses() throws Exception {
        for (String text : List.of(SECRET, "token=" + VALUE, PRIVATE, "\u202E", PROMPT)) {
            String json = "{\"content\":[{\"type\":\"text\",\"text\":" + new Gson().toJson(text) + "}]}";
            var client = new AgentClient(request -> new AgentHttp.Reply(200, json.getBytes(StandardCharsets.UTF_8)));
            try {
                String answer = client.run(Provider.MRGREEN, AgentClient.LITE, PROMPT, false, null, null, null);
                assert text.equals(PROMPT) && answer.equals(PROMPT);
            } catch (IOException blocked) {
                assert !text.equals(PROMPT);
                assert blocked.getMessage().contains("ocultó");
                assert !blocked.getMessage().contains(text);
            }
        }
    }

    private static Component find(Container root, Predicate<Component> match) {
        for (Component child : root.getComponents()) {
            if (match.test(child)) return child;
            if (child instanceof Container nested) {
                Component found = find(nested, match);
                if (found != null) return found;
            }
        }
        return null;
    }

    private static void testPanel() throws Exception {
        Path root = Files.createTempDirectory("bloodcode-safety-").toRealPath();
        Path sensitive = root.resolve(".env.example");
        Path regular = root.resolve("sample.txt");
        try {
            Files.writeString(sensitive, "ordinary text");
            Files.writeString(regular, SECRET);
            SwingUtilities.invokeAndWait(() -> {
                BloodCode.theme();
                var window = new BloodCode(root);
                try {
                    JMenu menu = window.frame.getJMenuBar().getMenu(2);
                    JMenuItem review = null;
                    for (Component item : menu.getMenuComponents()) {
                        if (item instanceof JMenuItem entry && entry.getText().equals("Revisión de seguridad…")) {
                            review = entry;
                        }
                    }
                    assert review != null && review.getAccelerator().equals(KeyStroke.getKeyStroke("ctrl shift U"));
                    var panel = window.agents;
                    var task = (JTextArea) find(panel, c -> "task".equals(c.getName()));
                    var attach = (JCheckBox) find(panel, c -> c instanceof JCheckBox b && b.getText().equals("Adjuntar selección"));
                    var edit = (JCheckBox) find(panel, c -> c instanceof JCheckBox b && b.getText().equals("Permitir edición"));
                    var provider = (JComboBox<?>) find(panel, c -> c instanceof JComboBox<?> b
                            && b.getItemCount() > 0 && b.getItemAt(0).toString().contains("API directa"));
                    var model = (JComboBox<?>) find(panel, c -> c instanceof JComboBox<?> b && AgentClient.LITE.equals(b.getItemAt(0)));
                    task.setText(PROMPT);
                    String lite = panel.safetyReport();
                    assert lite.contains("sin clave") && lite.contains("https://chat.mrgreen.sh/") && !lite.contains(PROMPT);
                    attach.setSelected(true);
                    window.tabs.open(sensitive);
                    String report = panel.safetyReport();
                    assert report.contains("bloqueado") && !report.contains(".env");
                    window.tabs.open(regular);
                    var tabs = (JTabbedPane) find(window.tabs, c -> c instanceof JTabbedPane);
                    ((RTextScrollPane) tabs.getSelectedComponent()).getTextArea().selectAll();
                    report = panel.safetyReport();
                    assert report.contains("credencial") && !report.contains(VALUE) && !report.contains("sample.txt");
                    task.setText("");
                    assert panel.safetyReport().contains("credencial");
                    task.setText(PROMPT);
                    provider.setSelectedItem("Claude Code");
                    model.setSelectedItem("mrgreen/code");
                    edit.setSelected(true);
                    assert !attach.isSelected();
                    String paid = panel.safetyReport();
                    assert paid.contains("https://api.mrgreen.sh/v1/messages") && paid.contains("Clave de MrGreen");
                    assert paid.contains("Solicitada") && paid.contains("tus permisos") && paid.contains("ejecutable");
                    assert task.getText().equals(PROMPT) && !panel.running();
                    panel.addSafetyTask();
                    assert task.getText().startsWith(PROMPT + "\n") && task.getText().contains("permisos");
                    assert !edit.isSelected() && !attach.isSelected() && !panel.running();
                } finally {
                    window.frame.dispose();
                }
            });
        } finally {
            Files.deleteIfExists(sensitive);
            Files.deleteIfExists(regular);
            Files.delete(root);
        }
    }
}
