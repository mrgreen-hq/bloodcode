package bloodcode;

import java.nio.file.Files;
import java.nio.file.Path;

/** Both editors consume the exact same synthetic decisions in their normal test jobs. */
public final class AgentCorpusTest {
    private AgentCorpusTest() {}

    public static void main(String[] args) throws Exception {
        int count = 0;
        for (String line : Files.readAllLines(Path.of("desktop/test/fixtures/agent-safety.tsv"))) {
            String[] fields = line.split("\t", -1);
            String sample = fields[2].replace("<PEM>", "-----BEGIN").replace("<NL>", "\n").replace("<RLO>", "\u202E").replace("<NULL>", "\0");
            String actual = switch (fields[0]) {
                case "path" -> AgentSafety.sensitiveAttachment(sample) ? "sensitive" : "allow";
                case "text" -> AgentSafety.risk(sample).isEmpty() ? "allow" : AgentSafety.risk(sample);
                default -> throw new AssertionError("Unknown case");
            };
            count++;
            if (fields.length != 3 || !actual.equals(fields[1])) throw new AssertionError("Corpus row " + count);
        }
        if (count != 34) throw new AssertionError("Unexpected corpus size");
        System.out.println("AgentCorpusTest OK (" + count + ")");
    }
}
