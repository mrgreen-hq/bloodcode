package bloodcode;

import static bloodcode.AgentClient.Provider.ANTIGRAVITY;
import static bloodcode.AgentClient.Provider.CLAUDE;
import static bloodcode.AgentClient.Provider.CODEX;
import static bloodcode.AgentClient.Provider.MRGREEN;
import static bloodcode.AgentClient.Provider.OPENCODE;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.IOException;
import java.net.http.HttpRequest;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.time.Duration;
import java.util.Arrays;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Flow;
import java.util.concurrent.FutureTask;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;

/** Offline checks. The only executable launched by this test is its own Java runtime. */
public final class AgentTest {
    private static final String LITE = "mrgreen/lite";
    private static final String PAID = "mrgreen/code";
    private static final String KEY = "synthetic-test-key";
    private static final String PROMPT = "--auto 'literal' && $(false)\nHola \"🤖\"";
    // The JDK 21 java.exe launcher converts argv to the Windows ANSI code page.
    // Exercise its quoting independently of the UTF-8 response stream.
    private static final String CHILD_ARGUMENT = "--auto 'literal' && $(false)\nHola \"test\"";
    private static final String PUBLIC = "https://chat.mrgreen.sh/api/bloodcode";
    private static final String API = "https://api.mrgreen.sh";
    private static final String LITE_REPLY = """
            {"role":"assistant","content":[{"type":"text","text":"Una"},
              {"type":"thinking","thinking":"hidden"},{"type":"text","text":"respuesta"}]}""";
    private static final String PAID_REPLY = """
            {"choices":[{"message":{"role":"assistant","content":"Respuesta synthetic-test-key"}}]}""";

    private AgentTest() {}

    public static void main(String[] args) throws Exception {
        if (args.length != 0) {
            fixture(args);
            return;
        }
        if (!AgentTest.class.desiredAssertionStatus()) throw new IllegalStateException("Run with -ea");
        catalog();
        requests();
        failures();
        responseLimit();
        arguments();
        processes();
        cancellation();
        System.out.println("AgentTest OK");
    }

    private static void catalog() {
        var models = AgentClient.models(MRGREEN);
        assert models.equals(List.of(LITE, PAID, "mrgreen/reason", "mrgreen/fast", "mrgreen/pro",
                "mrgreen/judge", "mrgreen/capable", "mrgreen/economy"));
        assert AgentClient.models(CLAUDE).equals(List.of(LITE, PAID, "mrgreen/reason", ""));
        for (String model : models) {
            assert AgentClient.requiresKey(MRGREEN, model) == !model.equals(LITE);
            assert !AgentClient.canEdit(MRGREEN, model);
            boolean supported = AgentClient.models(CLAUDE).contains(model);
            assert AgentClient.validate(CLAUDE, model, PROMPT, false).isEmpty() == supported;
            assert AgentClient.requiresKey(CLAUDE, model) == (supported && !model.equals(LITE));
            assert AgentClient.canEdit(CLAUDE, model) == (supported && !model.equals(LITE));
        }
        assert AgentClient.destination(CLAUDE, PAID).equals(API + "/v1/messages");
        assert AgentClient.destination(CLAUDE, LITE).equals(PUBLIC + "/v1/messages");
        for (var provider : AgentClient.Provider.values()) {
            for (String bad : List.of("mrgreen/wrong", "MRGREEN/lite", "mrgreen/Lite", "mrgreen/lite ",
                    "mrgreen/lite/", "mrgreen/lite\n", "--model", "a\0b", "abc ".repeat(80))) {
                assert !AgentClient.validate(provider, bad, PROMPT, false).isEmpty();
                assert AgentClient.destination(provider, bad).isEmpty();
            }
            assert !AgentClient.validate(provider, LITE, PROMPT, true).isEmpty();
            if (provider == MRGREEN) continue;
            assert !AgentClient.requiresKey(provider, "other/model");
            assert AgentClient.validate(provider, "other/model", PROMPT, true).isEmpty();
            assert AgentClient.validate(provider, "", PROMPT, false).isEmpty();
            if (provider != CLAUDE) assert !AgentClient.validate(provider, PAID, PROMPT, false).isEmpty();
        }
        assert !AgentClient.validate(MRGREEN, "", PROMPT, false).isEmpty();
        assert !AgentClient.validate(CLAUDE, LITE, " ", false).isEmpty();
        assert !AgentClient.validate(MRGREEN, PAID, "a\0b", false).isEmpty();
        assert !AgentClient.validate(MRGREEN, PAID, "ñ".repeat(48_001), false).isEmpty();
        assert AgentClient.validate(MRGREEN, LITE, "🤖".repeat(5000), false).isEmpty();
        assert !AgentClient.validate(CLAUDE, LITE, "🤖".repeat(5000) + ".", false).isEmpty();
    }

    private static JsonObject body(HttpRequest request) throws Exception {
        var result = new CompletableFuture<String>();
        request.bodyPublisher().orElseThrow().subscribe(new Flow.Subscriber<>() {
            private final ByteArrayOutputStream data = new ByteArrayOutputStream();
            public void onSubscribe(Flow.Subscription stream) { stream.request(Long.MAX_VALUE); }
            public void onNext(ByteBuffer chunk) {
                byte[] bytes = new byte[chunk.remaining()];
                chunk.get(bytes);
                data.writeBytes(bytes);
            }
            public void onError(Throwable failure) { result.completeExceptionally(failure); }
            public void onComplete() { result.complete(data.toString(StandardCharsets.UTF_8)); }
        });
        return JsonParser.parseString(result.get(2, TimeUnit.SECONDS)).getAsJsonObject();
    }

    private static AgentHttp.Reply reply(int code, String text) {
        return new AgentHttp.Reply(code, text.getBytes(StandardCharsets.UTF_8));
    }

    private static void requests() throws Exception {
        for (var model : AgentClient.models(MRGREEN)) {
            boolean lite = model.equals(LITE);
            AgentClient client = new AgentClient(request -> {
                assert request.method().equals("POST");
                assert request.timeout().orElseThrow().equals(Duration.ofMinutes(3));
                assert request.uri().toString().equals(lite ? PUBLIC + "/v1/messages" : API + "/v1/chat/completions");
                var headers = request.headers();
                assert headers.firstValue("x-api-key").isEmpty();
                assert headers.firstValue("Authorization").orElse("").equals(lite ? "" : "Bearer " + KEY);
                assert headers.firstValue("anthropic-version").orElse("").equals(lite ? "2023-06-01" : "");
                var body = body(request);
                assert !body.toString().contains(KEY);
                assert body.get("model").getAsString().equals(model);
                assert !body.get("stream").getAsBoolean();
                assert body.has("max_tokens") == lite;
                if (lite) assert body.get("max_tokens").getAsInt() == 2048;
                var messages = body.getAsJsonArray("messages");
                assert messages.size() == 1;
                assert messages.get(0).getAsJsonObject().get("role").getAsString().equals("user");
                assert messages.get(0).getAsJsonObject().get("content").getAsString().equals(PROMPT);
                return reply(200, lite ? LITE_REPLY : PAID_REPLY);
            });
            char[] key = lite ? new char[0] : KEY.toCharArray();
            String answer = client.run(MRGREEN, model, PROMPT, false, key, null, null);
            assert answer.equals(lite ? "Una\nrespuesta" : "Respuesta [clave oculta]");
            assert Arrays.equals(key, new char[key.length]);
        }
    }

    @FunctionalInterface
    private interface Task { void run() throws Exception; }

    private static String expectFailure(Task task) throws Exception {
        try {
            task.run();
            throw new AssertionError("Expected rejection");
        } catch (IOException | IllegalArgumentException | IllegalStateException expected) {
            assert !expected.toString().contains(KEY);
            assert !expected.toString().contains("hidden");
            return expected.getMessage();
        }
    }

    private static void failures() throws Exception {
        var offline = new AgentClient(req -> { throw new AssertionError("Unexpected request"); });
        for (String invalid : List.of("", "bad key", "bad\nkey", "bad\\key", "{bad}", "bad\"",
                "x".repeat(4097), "bloodcode-public", PROMPT.substring(0, 6))) {
            char[] key = invalid.toCharArray();
            expectFailure(() -> offline.run(MRGREEN, PAID, PROMPT, false, key, null, null));
            assert Arrays.equals(key, new char[key.length]);
        }
        expectFailure(() -> offline.run(MRGREEN, LITE, PROMPT, false, KEY.toCharArray(), null, null));
        expectFailure(() -> offline.run(MRGREEN, "mrgreen/other", PROMPT, false, null, null, null));
        expectFailure(() -> offline.run(CLAUDE, PAID, PROMPT, false, null, null, null));
        expectFailure(() -> offline.run(CLAUDE, LITE, PROMPT, true, null, null, null));
        expectFailure(() -> offline.run(CODEX, "normal", PROMPT, false, KEY.toCharArray(), null, null));
        expectFailure(() -> offline.run(CLAUDE, LITE, PROMPT, false, null, Path.of("."), Path.of("claude")));
        for (var response : List.of(reply(302, LITE_REPLY), reply(429, KEY), reply(500, "hidden"),
                reply(200, PAID_REPLY), reply(200, "hidden"), reply(200, LITE_REPLY + " hidden"),
                reply(200, "{\"error\":\"hidden\",\"content\":[{\"type\":\"text\",\"text\":\"hidden\"}]}"),
                reply(200, "{\"content\":[{\"type\":\"tool_use\",\"text\":\"hidden\"}]}"),
                reply(200, LITE_REPLY.replace("assistant", "user")), reply(200, "x".repeat(125_001)),
                new AgentHttp.Reply(200, new byte[] {(byte) 0xff}))) {
            var client = new AgentClient(req -> response);
            expectFailure(() -> client.run(MRGREEN, LITE, PROMPT, false, null, null, null));
        }
        var client = new AgentClient(req -> { throw new IOException(KEY); });
        expectFailure(() -> client.run(MRGREEN, PAID, PROMPT, false, KEY.toCharArray(), null, null));
    }

    private static void responseLimit() {
        var subscriber = new AgentHttp.LimitedBody();
        var cancelled = new AtomicBoolean();
        subscriber.onSubscribe(new Flow.Subscription() {
            public void request(long count) {}
            public void cancel() { cancelled.set(true); }
        });
        subscriber.onNext(List.of(ByteBuffer.allocate(124_999), ByteBuffer.allocate(1)));
        assert !cancelled.get();
        subscriber.onNext(List.of(ByteBuffer.allocate(1)));
        assert cancelled.get();
        assert subscriber.getBody().toCompletableFuture().isCompletedExceptionally();
    }

    private static void arguments() {
        Path executable = Path.of("example.exe").toAbsolutePath();
        for (boolean edit : List.of(false, true)) {
            var config = JsonParser.parseString(AgentClient.openConfig(edit)).getAsJsonObject();
            assert config.getAsJsonObject("mcp").getAsJsonObject("servers").isEmpty();
            var policy = config.getAsJsonArray("policies").get(0).getAsJsonObject();
            assert policy.get("action").getAsString().equals("mcp.use");
            assert policy.get("effect").getAsString().equals("deny");
            if (!edit) {
                var plan = config.getAsJsonObject("agents").getAsJsonObject("plan");
                assert plan.getAsJsonArray("permissions").equals(config.getAsJsonArray("permissions"));
            }
        }
        for (var provider : List.of(CLAUDE, CODEX, OPENCODE, ANTIGRAVITY)) {
            for (boolean edit : List.of(false, true)) {
                var command = AgentClient.command(provider, "", PROMPT, edit, "", executable).command();
                assert command.getFirst().equals(executable.toString());
                assert command.getLast().equals(PROMPT);
                assert command.get(command.size() - 2).equals(provider == ANTIGRAVITY ? "-p" : "--");
                assert !command.contains("--model") && !command.contains("--auto");
                assert command.contains(switch (provider) {
                    case CLAUDE -> edit ? "acceptEdits" : "plan";
                    case CODEX -> edit ? "workspace-write" : "read-only";
                    case OPENCODE -> edit ? "build" : "plan";
                    case ANTIGRAVITY -> edit ? "accept-edits" : "plan";
                    default -> throw new AssertionError();
                });
            }
        }
        for (String model : List.of(LITE, PAID, "mrgreen/reason")) {
            boolean lite = model.equals(LITE);
            var process = AgentClient.command(CLAUDE, model, PROMPT, !lite, lite ? "" : KEY, executable);
            var args = process.command();
            assert args.containsAll(List.of("--bare", "--strict-mcp-config", "--restricted",
                    "--disable-slash-commands", "--no-session-persistence", "--model", model));
            assert !args.contains("--mcp-config") && !args.toString().contains(KEY);
            assert args.get(args.indexOf("--tools") + 1).equals(lite ? "" : "Read,Glob,Grep,Edit,Write");
            var env = process.environment();
            assert env.get("ANTHROPIC_API_KEY").equals(lite ? "bloodcode-public" : KEY);
            assert env.get("ANTHROPIC_BASE_URL").equals(lite ? PUBLIC : API);
            assert env.get("ANTHROPIC_MODEL").equals(model);
            assert env.get("CLAUDE_CODE_SUBAGENT_MODEL").equals(model);
            assert env.containsKey("CLAUDE_CODE_MAX_OUTPUT_TOKENS") == lite;
            for (String variable : List.of("ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_CUSTOM_HEADERS", "HTTPS_PROXY",
                    "NODE_OPTIONS", "CLAUDE_CODE_OAUTH_TOKEN", "OPENAI_API_KEY", "OPENCODE_CONFIG")) {
                assert !env.containsKey(variable);
            }
        }
    }

    private static ProcessBuilder child(String mode) {
        String java = File.separatorChar == '\\' ? "java.exe" : "java";
        Path executable = Path.of(System.getProperty("java.home"), "bin", java);
        var child = new ProcessBuilder(executable.toString(), "-cp", System.getProperty("java.class.path"),
                AgentTest.class.getName(), mode, CHILD_ARGUMENT);
        child.environment().put("TEST_FIXTURE", KEY);
        return child;
    }

    private static void fixture(String[] args) throws Exception {
        System.err.println("hidden " + System.getenv("TEST_FIXTURE"));
        switch (args[0]) {
            case "ok" -> {
                if (System.in.read() != -1) throw new AssertionError();
                System.out.write((args[1] + " 🤖").getBytes(StandardCharsets.UTF_8));
            }
            case "error" -> {
                System.out.println("hidden " + System.getenv("TEST_FIXTURE"));
                System.exit(3);
            }
            case "large" -> System.out.print("x".repeat(131_073));
            case "timeout" -> Thread.sleep(30_000);
            default -> throw new AssertionError();
        }
    }

    private static void processes() throws Exception {
        var limit = Duration.ofSeconds(10);
        String output = AgentClient.execute(child("ok"), limit);
        assert output.equals(CHILD_ARGUMENT + " 🤖");
        assert expectFailure(() -> AgentClient.execute(child("error"), limit)).contains("3");
        assert expectFailure(() -> AgentClient.execute(child("large"), limit)).contains("límite");
        assert expectFailure(() -> AgentClient.execute(child("timeout"), Duration.ofMillis(200))).contains("tiempo");
    }

    private static void cancellation() throws Exception {
        var pending = new AgentClient(req -> { throw new AssertionError("Started after cancellation"); });
        var unused = KEY.toCharArray();
        pending.cancel();
        try {
            pending.run(MRGREEN, PAID, PROMPT, false, unused, null, null);
            throw new AssertionError("Cancelled task finished");
        } catch (InterruptedException expected) {
            assert Arrays.equals(unused, new char[unused.length]);
            assert !Thread.currentThread().isInterrupted();
        }
        var started = new CountDownLatch(1);
        var client = new AgentClient(req -> {
            started.countDown();
            Thread.sleep(30_000);
            throw new AssertionError("Task did not cancel");
        });
        var key = KEY.toCharArray();
        var task = new FutureTask<>(() -> {
            try {
                client.run(MRGREEN, PAID, PROMPT, false, key, null, null);
                return false;
            } catch (InterruptedException interrupted) {
                return true;
            }
        });
        Thread.startVirtualThread(task);
        assert started.await(3, TimeUnit.SECONDS);
        expectFailure(() -> client.run(MRGREEN, LITE, PROMPT, false, null, null, null));
        client.cancel();
        assert task.get(3, TimeUnit.SECONDS);
        assert Arrays.equals(key, new char[key.length]);
        client.cancel();
    }
}
