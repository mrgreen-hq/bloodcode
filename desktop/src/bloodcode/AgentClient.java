package bloodcode;

import java.io.File;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.attribute.PosixFilePermission;
import java.time.Duration;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.FutureTask;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.regex.Pattern;

/** One client per confirmed task. Cancellation is terminal, including before the worker starts. */
final class AgentClient {
    enum Provider { MRGREEN, CLAUDE, CODEX, OPENCODE, ANTIGRAVITY }

    static final String LITE = "mrgreen/lite";
    private static final String API = "https://api.mrgreen.sh";
    private static final String PUBLIC = "https://chat.mrgreen.sh/api/bloodcode";
    private static final String MARKER = "bloodcode-public";
    private static final List<String> GREEN = List.of(LITE, "mrgreen/code", "mrgreen/reason",
            "mrgreen/fast", "mrgreen/pro", "mrgreen/judge", "mrgreen/capable", "mrgreen/economy");
    private static final List<String> CLAUDE = List.of(LITE, "mrgreen/code", "mrgreen/reason", "");
    private static final Pattern MODEL = Pattern.compile("[a-zA-Z0-9][a-zA-Z0-9._/+@:#-]{0,159}");
    private static final boolean WINDOWS = File.separatorChar == '\\';
    private static final int MAX_OUTPUT = 131_072;

    static {
        // On JDK 21 for Windows, legacy ProcessBuilder quoting can split prompt
        // text and JSON arguments at embedded quotes. Require .exe quoting.
        if (WINDOWS) System.setProperty("jdk.lang.Process.allowAmbiguousCommands", "false");
    }

    private final AgentHttp.Transport transport;
    private Thread active;
    private boolean cancelled;

    AgentClient() { this(AgentHttp::send); }
    AgentClient(AgentHttp.Transport transport) { this.transport = transport; }

    static List<String> models(Provider provider) {
        return switch (provider) {
            case MRGREEN -> GREEN;
            case CLAUDE -> CLAUDE;
            default -> List.of("");
        };
    }

    private static boolean green(Provider provider, String model) {
        return model != null && !model.isEmpty() && models(provider).contains(model);
    }

    private static boolean validModel(Provider provider, String model) {
        if (model == null) return false;
        if (models(provider).contains(model)) return true;
        return provider != Provider.MRGREEN && MODEL.matcher(model).matches()
                && !model.toLowerCase(Locale.ROOT).startsWith("mrgreen/")
                && AgentSafety.risk(model).isEmpty();
    }

    static boolean requiresKey(Provider provider, String model) {
        return green(provider, model) && !LITE.equals(model);
    }

    static boolean canEdit(Provider provider, String model) {
        return provider != Provider.MRGREEN && !LITE.equals(model) && validModel(provider, model);
    }

    static String destination(Provider provider, String model) {
        if (!validModel(provider, model)) return "";
        if (LITE.equals(model)) return PUBLIC + "/v1/messages";
        if (provider == Provider.MRGREEN) return API + "/v1/chat/completions";
        if (green(provider, model)) return API + "/v1/messages";
        return "Proveedor configurado en la CLI";
    }

    static String validate(Provider provider, String model, String prompt, boolean edit) {
        if (!validModel(provider, model)) return "Elige un modelo válido para este proveedor.";
        if (edit && !canEdit(provider, model)) return "Este modelo solo admite consultas de texto.";
        if (prompt == null || prompt.isBlank()) return "Escribe una tarea.";
        if (LITE.equals(model) && prompt.length() > 10_000) {
            return "Reduce la tarea y su contexto a 10 000 unidades UTF-16 para Lite.";
        }
        if (prompt.length() > 96_000 || prompt.getBytes(StandardCharsets.UTF_8).length > 96_000) {
            return "Reduce la tarea y su contexto a 96 kB.";
        }
        if (WINDOWS && provider != Provider.MRGREEN && prompt.length() > 15_000) {
            return "En Windows reduce la tarea de la CLI a 15 000 unidades UTF-16.";
        }
        return AgentSafety.promptProblem(prompt);
    }

    /** The dialog and worker check the same immutable text and attachment origin. */
    record Draft(Provider provider, String model, String prompt, boolean edit, String attachment) {
        String problem() {
            if (attachment != null) {
                if (attachment.isEmpty()) return "Selecciona el fragmento que quieras compartir.";
                if (AgentSafety.sensitiveAttachment(attachment)) {
                    return "El archivo puede contener secretos. Desactiva «Adjuntar selección».";
                }
            }
            return validate(provider, model, prompt, edit);
        }

        @Override public String toString() { return "Draft[" + provider + "]"; }
    }

    synchronized void cancel() {
        cancelled = true;
        if (active != null) active.interrupt();
    }

    /** Consumes the key buffer even on validation failure or cancellation. */
    String run(Provider provider, String model, String prompt, boolean edit, char[] key,
               Path project, Path executable) throws Exception {
        return run(new Draft(provider, model, prompt, edit, null), key, project, executable);
    }

    String run(Draft draft, char[] key, Path project, Path executable) throws Exception {
        try {
            synchronized (this) {
                if (cancelled) throw new InterruptedException();
                if (active != null) throw new IllegalStateException("Ya hay una tarea en curso.");
                active = Thread.currentThread();
            }
            String problem = draft.problem();
            if (!problem.isEmpty()) throw new IllegalArgumentException(problem);
            Provider provider = draft.provider();
            String model = draft.model();
            String prompt = draft.prompt();
            String token = key == null ? "" : new String(key);
            if (requiresKey(provider, model)) {
                if (token.isEmpty() || token.length() > 4096 || MARKER.equals(token) ||
                        token.chars().anyMatch(c -> c < 33 || c > 126 || "\"\\{}".indexOf(c) >= 0)) {
                    throw new IllegalArgumentException("Introduce una clave API válida de MrGreen.");
                }
                if (prompt.contains(token)) throw new IllegalArgumentException("Quita la clave de la tarea.");
            } else if (!token.isEmpty()) {
                throw new IllegalArgumentException("Deja la clave de MrGreen en blanco para este modelo.");
            }
            if (Thread.interrupted()) throw new InterruptedException();
            String answer = provider == Provider.MRGREEN
                    ? AgentHttp.ask(transport, model, prompt, token)
                    : cli(provider, model, prompt, draft.edit(), token, project, executable);
            synchronized (this) {
                if (Thread.interrupted() || cancelled) throw new InterruptedException();
            }
            if (answer.isBlank()) throw new IOException("El agente no devolvió un mensaje válido.");
            if (!AgentSafety.risk(answer).isEmpty()) {
                throw new IOException("Se ocultó la respuesta por una posible credencial o un carácter de control.");
            }
            return token.isEmpty() ? answer : answer.replace(token, "[clave oculta]");
        } finally {
            if (key != null) Arrays.fill(key, '\0');
            synchronized (this) {
                if (active == Thread.currentThread()) active = null;
            }
        }
    }

    private static String cli(Provider provider, String model, String prompt, boolean edit, String token,
                              Path project, Path executable) throws Exception {
        if (project == null || !Files.isDirectory(project)) throw new IOException("Abre una carpeta de proyecto.");
        if (executable == null || !executable.isAbsolute()) {
            throw new IOException("Elige un ejecutable de confianza con ruta absoluta.");
        }
        Path program = executable.toRealPath();
        if (!Files.isRegularFile(program) || !Files.isExecutable(program) ||
                (WINDOWS && !program.toString().toLowerCase(Locale.ROOT).endsWith(".exe")) ||
                (!WINDOWS && Files.getPosixFilePermissions(program).contains(PosixFilePermission.OTHERS_WRITE))) {
            throw new IOException("Comprueba los permisos del ejecutable. En Windows se necesita un .exe.");
        }
        ProcessBuilder process = command(provider, model, prompt, edit, token, program);
        process.directory(project.toRealPath().toFile());
        if (provider != Provider.OPENCODE) return execute(process, Duration.ofMinutes(5));

        // OpenCode 2 reads its policy in the server process. Use a private server
        // and a temporary configuration containing only fixed permissions.
        Path config = Files.createTempFile("bloodcode-", ".json");
        try {
            Files.writeString(config, openConfig(edit));
            process.environment().put("OPENCODE_CONFIG", config.toString());
            return execute(process, Duration.ofMinutes(5));
        } finally {
            Files.deleteIfExists(config);
        }
    }

    static ProcessBuilder command(Provider provider, String model, String prompt, boolean edit,
                                  String token, Path program) {
        var args = new ArrayList<String>();
        args.add(program.toString());
        boolean lite = LITE.equals(model);
        switch (provider) {
            case CLAUDE -> {
                if (green(provider, model)) args.add("--bare");
                if (lite) args.addAll(List.of("--system-prompt",
                        "Responde en texto. Sin herramientas ni acciones externas."));
                args.addAll(List.of("--print", "--output-format", "text", "--no-session-persistence",
                        "--restricted", "--disable-slash-commands", "--strict-mcp-config",
                        "--permission-mode", edit ? "acceptEdits" : "plan",
                        "--tools", lite ? "" : edit ? "Read,Glob,Grep,Edit,Write" : "Read,Glob,Grep"));
            }
            case CODEX -> args.addAll(List.of("exec", "--sandbox", edit ? "workspace-write" : "read-only",
                    "--ephemeral", "--ignore-user-config", "--skip-git-repo-check", "--color", "never"));
            case OPENCODE -> args.addAll(List.of("run", "--standalone", "--log-level", "none",
                    "--agent", edit ? "build" : "plan"));
            case ANTIGRAVITY -> args.addAll(List.of("--mode", edit ? "accept-edits" : "plan",
                    "--sandbox", "--print-timeout", "5m", "--disable-slash-commands", "--settings",
                    edit ? AGY_EDIT : AGY_REVIEW));
            case MRGREEN -> throw new IllegalArgumentException("La API directa no usa ejecutable.");
        }
        if (!model.isEmpty()) args.addAll(List.of("--model", model));
        args.add(provider == Provider.ANTIGRAVITY ? "-p" : "--");
        args.add(prompt);
        var process = new ProcessBuilder(args);
        var env = process.environment();
        if (green(provider, model)) isolatedEnvironment(env, model, token);
        env.put("NO_COLOR", "1");
        env.put("TERM", "dumb");
        return process;
    }

    private static void isolatedEnvironment(Map<String, String> env, String model, String token) {
        // Do not inherit OAuth, alternate credentials, plugins, proxies, custom
        // headers or Node options. A paid token belongs to this child alone.
        env.clear();
        if (WINDOWS) {
            for (String name : List.of("SystemRoot", "WINDIR", "USERPROFILE", "LOCALAPPDATA",
                    "APPDATA", "TEMP", "TMP")) {
                String value = System.getenv(name);
                if (value != null) env.put(name, value);
            }
            String root = env.getOrDefault("SystemRoot", "C:\\Windows");
            env.put("PATH", root + "\\System32;" + root);
        } else {
            env.put("HOME", System.getProperty("user.home"));
            env.put("LANG", "C.UTF-8");
            env.put("PATH", "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin");
        }
        boolean lite = LITE.equals(model);
        env.put("ANTHROPIC_BASE_URL", lite ? PUBLIC : API);
        env.put("ANTHROPIC_API_KEY", lite ? MARKER : token);
        for (String name : List.of("ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_HAIKU_MODEL",
                "ANTHROPIC_DEFAULT_SONNET_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL", "CLAUDE_CODE_SUBAGENT_MODEL")) {
            env.put(name, model);
        }
        env.put("CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST", "1");
        env.put("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", "1");
        env.put("DISABLE_AUTOUPDATER", "1");
        if (lite) {
            env.put("MAX_THINKING_TOKENS", "0");
            env.put("CLAUDE_CODE_MAX_OUTPUT_TOKENS", "2048");
        }
    }

    static String execute(ProcessBuilder builder, Duration timeout) throws Exception {
        if (Thread.interrupted()) throw new InterruptedException();
        Process child;
        try {
            child = builder.redirectError(ProcessBuilder.Redirect.DISCARD).start();
        } catch (IOException | IllegalArgumentException failure) {
            // Some launch errors include the literal argument in their message.
            throw new IOException("No se pudo iniciar la CLI. Revisa el ejecutable y la longitud de la tarea.");
        } finally {
            builder.environment().remove("ANTHROPIC_API_KEY");
        }
        var reader = new FutureTask<>(() -> child.getInputStream().readNBytes(MAX_OUTPUT + 1));
        try {
            long deadline = System.nanoTime() + timeout.toNanos();
            child.getOutputStream().close();
            Thread.startVirtualThread(reader);
            byte[] bytes = reader.get(timeout.toNanos(), TimeUnit.NANOSECONDS);
            if (bytes.length > MAX_OUTPUT) throw new IOException("La respuesta de la CLI supera el límite.");
            if (!child.waitFor(deadline - System.nanoTime(), TimeUnit.NANOSECONDS)) throw new TimeoutException();
            if (child.exitValue() != 0) {
                throw new IOException("La CLI terminó con código " + child.exitValue() +
                        ". Comprueba la versión, el modelo y la autenticación.");
            }
            return StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(bytes)).toString();
        } catch (TimeoutException expired) {
            throw new IOException("Se agotó el tiempo de la tarea.");
        } finally {
            if (child.isAlive()) {
                child.descendants().forEach(ProcessHandle::destroyForcibly);
                child.destroyForcibly();
            }
            reader.cancel(true);
        }
    }

    private static final String AGY_REVIEW = """
            {"toolPermission":"request-review","allowNonWorkspaceAccess":false,
             "permissions":{"deny":["write_file(*)","command(*)","mcp(*)","read_url(*)","execute_url(*)","download_url(*)"]}}
            """;
    private static final String AGY_EDIT = """
            {"toolPermission":"request-review","allowNonWorkspaceAccess":false,
             "permissions":{"deny":["command(*)","mcp(*)"]}}
            """;
    static String openConfig(boolean edit) {
        String extra = edit ? "" : """
                ,"permissions":%1$s,"agents":{"plan":{"permissions":%1$s}}
                """.formatted(REVIEW_RULES);
        return """
                {"mcp":{"servers":{}},"policies":[{"action":"mcp.use","resource":"*","effect":"deny"}]%s}
                """.formatted(extra);
    }

    private static final String REVIEW_RULES = """
            [{"action":"*","resource":"*","effect":"deny"},
             {"action":"read","resource":"*","effect":"allow"},
             {"action":"glob","resource":"*","effect":"allow"},
             {"action":"grep","resource":"*","effect":"allow"},
             {"action":"read","resource":"*.env*","effect":"deny"},
             {"action":"edit","resource":"*","effect":"deny"},
             {"action":"shell","resource":"*","effect":"deny"},
             {"action":"subagent","resource":"*","effect":"deny"},
             {"action":"external_directory","resource":"*","effect":"deny"}]
            """;
}
