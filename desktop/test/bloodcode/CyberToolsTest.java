package bloodcode;

import java.util.List;

/** Offline alert aggregation. All identifiers and inputs are synthetic. */
public final class CyberToolsTest {
    private static final String ONE = "Total 1 · Crítica 0 · Alta 1 · Media 0 · Baja 0";
    private static final String THREE = "Total 3 · Crítica 0 · Alta 2 · Media 0 · Baja 1";
    private static final String MARKER = "private-fixture";
    private static final String HIGH = "{\"rule\":{\"level\":8}}";
    private static final String SECRET = "ghp_" + "f".repeat(16);

    private CyberToolsTest() {}

    public static void main(String[] args) {
        if (!CyberToolsTest.class.desiredAssertionStatus()) throw new AssertionError("Run with -ea");
        wazuh();
        elastic();
        sentinel();
        strictJson();
        bounds();
        drafts();
        System.out.println("CyberToolsTest OK");
    }

    private static void rejects(Runnable call) {
        try {
            call.run();
            throw new AssertionError("Expected the whole input to be rejected");
        } catch (IllegalArgumentException expected) {
            assert expected.getCause() == null;
            assert !expected.getMessage().contains(MARKER);
            assert !expected.getMessage().contains(SECRET);
            assert !expected.getMessage().contains("Total ");
        }
    }

    private static void wazuh() {
        assert ONE.equals(CyberTools.summary("wazuh", HIGH));
        assert THREE.equals(CyberTools.summary("wazuh", """
                {"hits":{"total":2000,"hits":[{"_source":{"rule":{"level":"8"}}},
                 {"_source":{"rule":{"level":11}}},{"_source":{"rule":{"level":"0003"}}}]}}"""));
        assert CyberTools.summary("wazuh", """
                [{"rule":{"level":0}},{"rule":{"level":3}},{"rule":{"level":4}},{"rule":{"level":7}},
                 {"rule":{"level":8}},{"rule":{"level":11}},{"rule":{"level":12}},{"rule":{"level":15}}]""")
                .equals("Total 8 · Crítica 2 · Alta 2 · Media 2 · Baja 2");
        for (String value : List.of("null", "false", "{}", "[]", "-1", "-0", "16", "1.0", "5e0",
                "\" 1\"", "\"+1\"", "\"١\"", "\"" + "9".repeat(21) + "\"")) {
            rejects(() -> CyberTools.summary("wazuh", "[" + HIGH + ",{\"rule\":{\"level\":" + value + "}}]"));
        }
        rejects(() -> CyberTools.summary("wazuh", "{\"hits\":{\"hits\":[" + HIGH + "]}}"));
    }

    private static void elastic() {
        assert THREE.equals(CyberTools.summary("elastic", """
                {"hits":{"hits":[{"_source":{"kibana.alert.severity":"high"}},
                {"_source":{"kibana":{"alert":{"severity":"HIGH"}}}},
                {"_source":{"signal":{"rule":{"severity":"Informational"}}}}]}}"""));
        assert ONE.equals(CyberTools.summary("elastic", """
                {"signal":{"rule":{"severity":"high"}},"kibana.alert.severity":"High"}"""));
        rejects(() -> CyberTools.summary("elastic", """
                {"kibana.alert.severity":"low","signal":{"rule":{"severity":"critical"}}}"""));
        rejects(() -> CyberTools.summary("elastic", """
                {"kibana.alert.severity":"low","hits":{"hits":[{"_source":{"kibana.alert.severity":"low"}}]}}"""));
        rejects(() -> CyberTools.summary("elastic", "{\"severity\":\"critical\"}"));
    }

    private static void sentinel() {
        assert THREE.equals(CyberTools.summary("sentinel", """
                {"value":[{"properties":{"severity":"High"}},{"severity":"high"},
                {"properties":{"severity":"low"},"severity":"Informational"}]}"""));
        assert ONE.equals(CyberTools.summary("sentinel", "{\"severity\":\"high\",\"properties\":{}}"));
        assert CyberTools.summary("sentinel", """
                [{"properties":{"severity":"critical"}},{"severity":"Medium"}]""")
                .equals("Total 2 · Crítica 1 · Alta 0 · Media 1 · Baja 0");
        for (String invalid : List.of("{\"value\":[]}", "{\"severity\":2}", "{\"severity\":\"urgent\"}",
                "{\"severity\":\"high\",\"properties\":{\"severity\":null}}",
                "{\"severity\":\"high\",\"value\":[{\"severity\":\"high\"}]}")) {
            rejects(() -> CyberTools.summary("sentinel", invalid));
        }
    }

    private static void strictJson() {
        for (String broken : List.of("", "   ", "[]", "{}", "null", "12", HIGH + "[]", HIGH + "// " + MARKER,
                "[1,]", "[" + HIGH + ",null]", "{rule:{level:10}}", "{\"rule\":{\"level\":1,\"level\":1}}",
                "{\"rule\":{\"level\":1},\"hidden\":{\"k\":1,\"\\u006b\":2}}",
                "{\"rule\":{\"level\":1},\"x\":\"\\uD800\"}", "{\"rule\":{\"level\":1},\"x\":NaN}",
                "{\"rule\":{\"level\":1},\"x\":" + "[".repeat(40) + "0" + "]".repeat(40) + "}")) {
            rejects(() -> CyberTools.summary("wazuh", broken));
        }
        rejects(() -> CyberTools.summary(null, HIGH));
        rejects(() -> CyberTools.summary("wazuh", null));
        rejects(() -> CyberTools.summary("unknown", HIGH));
        rejects(() -> CyberTools.summary("wazuh", "{\"rule\":{\"level\":9},\"x\":\"" + SECRET + "\"}"));
    }

    private static void bounds() {
        String twoHundred = "[" + (HIGH + ",").repeat(199) + HIGH + "]";
        assert CyberTools.summary("wazuh", twoHundred).startsWith("Total 200 · Crítica 0 · Alta 200 · ");
        rejects(() -> CyberTools.summary("wazuh", "[" + (HIGH + ",").repeat(200) + HIGH + "]"));
        String nested = "{\"rule\":{\"level\":8},\"x\":";
        assert ONE.equals(CyberTools.summary("wazuh", nested + "[".repeat(31) + "0" + "]".repeat(31) + "}"));
        rejects(() -> CyberTools.summary("wazuh", nested + "[".repeat(32) + "0" + "]".repeat(32) + "}"));
        String shell = "{\"rule\":{\"level\":8},\"x\":\"\"}";
        String full = shell.replace("\"\"", "\"" + "ñ" + "a".repeat(96_000 - shell.length() - 2) + "\"");
        assert ONE.equals(CyberTools.summary("wazuh", full));
        rejects(() -> CyberTools.summary("wazuh", full + " "));
    }

    private static void drafts() {
        String input = "{\"rule\":{\"level\":8},\"notes\":\"" + MARKER + "\",\"links\":[\"https://invalid.test\"]}";
        for (String skill : List.of("triage", "timeline", "remediation")) {
            String draft = CyberTools.draft(skill, "ABC155-sample_1", "wazuh", input);
            assert draft.startsWith("Plataforma · Wazuh\nCaso · ABC155-sample_1\nTarea · " + skill + "\n" + ONE);
            assert draft.contains("No ejecutes comandos") && draft.contains("hipótesis");
            assert !draft.contains(MARKER) && !draft.contains("invalid.test") && !draft.contains("level");
        }
        String guide = CyberTools.draft("timeline", "", "sentinel", "");
        assert guide.contains("Microsoft Sentinel") && guide.contains("Sin referencia");
        assert guide.contains("Sin alertas adjuntas") && !guide.contains("Total ");
        String longest = "R".repeat(40);
        assert CyberTools.draft("triage", longest, "elastic", "").contains(longest);
        for (String invalid : List.of("_1", "a.1", "ab\n", "a:b", "ö", longest + "1", SECRET)) {
            rejects(() -> CyberTools.draft("triage", invalid, "wazuh", ""));
        }
        rejects(() -> CyberTools.draft("triage", null, "wazuh", ""));
        rejects(() -> CyberTools.draft("triage", "", "wazuh", " "));
        rejects(() -> CyberTools.draft("triage", "", "wazuh", null));
        rejects(() -> CyberTools.draft("triage", "", "bad", ""));
        rejects(() -> CyberTools.draft("other", "", "wazuh", ""));
        rejects(() -> CyberTools.draft(null, "", "wazuh", ""));
    }
}
