package bloodcode;

import java.util.regex.Pattern;

/** Local checks on a single message. Only the finding category may leave this class. */
final class AgentSafety {
    private static final Pattern CONTROL = Pattern.compile("[\\x00\\u202A-\\u202E\\u2066-\\u2069]");
    private static final Pattern PRIVATE_KEY = Pattern.compile(
            "(?i)-----BEGIN (?:(?:RSA|EC|OPENSSH|ENCRYPTED|DSA) )?PRIVATE KEY-----");
    private static final Pattern AUTHORIZATION = Pattern.compile(
            "(?i)authorization:[ \\t]*+(?:bearer|basic)[ \\t]++[^\\s\"']{8}");
    private static final Pattern PREFIX = Pattern.compile("(?i)(?:sk-|ghp_|github_pat_|xoxb-)[a-z0-9_-]{16}");
    private static final Pattern ASSIGNMENT = Pattern.compile(
            "(?i)(?<![a-z0-9_-])(?:api[_-]?key|access_token|client_secret|password|token)"
            + "[\"']?\\s*+[:=]\\s*+[\"']?[a-z0-9_./+=-]{12}");
    private static final Pattern DIRECTORY = Pattern.compile("(?i)(?:^|/)\\.(?:ssh|aws)(?:/|\\z)");
    private static final Pattern NAME = Pattern.compile(
            "(?i)\\.env(?:\\..*)?|\\.npmrc|\\.netrc|\\.pypirc|credentials\\.json|id_rsa|id_ed25519",
            Pattern.DOTALL);
    private static final Pattern EXTENSION = Pattern.compile("(?i)\\.(?:pem|p12|pfx|key|jks)\\z");

    private AgentSafety() {}

    static String risk(String text) {
        if (CONTROL.matcher(text).find()) return "control";
        if (PRIVATE_KEY.matcher(text).find()) return "private-key";
        if (AUTHORIZATION.matcher(text).find() || PREFIX.matcher(text).find()
                || ASSIGNMENT.matcher(text).find()) return "credential";
        return "";
    }

    static boolean sensitiveAttachment(String path) {
        String normalized = path.replace('\\', '/');
        String file = normalized.substring(normalized.lastIndexOf('/') + 1);
        return DIRECTORY.matcher(normalized).find() || NAME.matcher(file).matches()
                || EXTENSION.matcher(file).find();
    }

    static String promptProblem(String text) {
        return switch (risk(text)) {
            case "control" -> "Quita los caracteres nulos o de dirección invisible de la tarea y su contexto.";
            case "private-key" -> "Quita la posible clave privada de la tarea o de la selección.";
            case "credential" -> "Quita la posible credencial de la tarea o de la selección.";
            default -> "";
        };
    }
}
