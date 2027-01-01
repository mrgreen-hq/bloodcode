package bloodcode;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.Strictness;
import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.List;
import java.util.StringJoiner;
import java.util.concurrent.CompletionStage;
import java.util.concurrent.Flow;
import java.util.concurrent.TimeUnit;

/** Direct MrGreen API. Only finalized requests cross the transport boundary. */
final class AgentHttp {
    private static final int MAX_REPLY = 125_000;
    private static final Duration TIMEOUT = Duration.ofMinutes(3);
    private static final Gson JSON = new GsonBuilder().setStrictness(Strictness.STRICT).create();

    private AgentHttp() {}

    @FunctionalInterface
    interface Transport {
        Reply send(HttpRequest request) throws Exception;
    }

    record Reply(int status, byte[] body) {}

    static String ask(Transport transport, String model, String prompt, String key) throws Exception {
        boolean lite = AgentClient.LITE.equals(model);
        var message = new JsonObject();
        message.addProperty("role", "user");
        message.addProperty("content", prompt);
        var messages = new JsonArray();
        messages.add(message);
        var body = new JsonObject();
        body.addProperty("model", model);
        body.addProperty("stream", false);
        body.add("messages", messages);

        var url = URI.create(AgentClient.destination(AgentClient.Provider.MRGREEN, model));
        var request = HttpRequest.newBuilder(url).timeout(TIMEOUT)
                .header("Accept", "application/json").header("Content-Type", "application/json");
        if (lite) {
            body.addProperty("max_tokens", 2048);
            request.header("anthropic-version", "2023-06-01");
        } else {
            request.header("Authorization", "Bearer " + key);
        }
        var post = request.POST(HttpRequest.BodyPublishers.ofString(JSON.toJson(body))).build();
        Reply reply;
        try {
            if (Thread.interrupted()) throw new InterruptedException();
            reply = transport.send(post);
        } catch (InterruptedException cancelled) {
            throw cancelled;
        } catch (Exception failure) {
            // HTTP client diagnostics, including header values, stay out of the UI.
            throw new IOException("Sin respuesta de MrGreen. Revisa la conexión y el tamaño de la respuesta.");
        }
        if (reply.status() == 429) throw new IOException("Se agotó la cuota. Intenta más tarde.");
        if (reply.status() < 200 || reply.status() >= 300) {
            String hint = lite ? "Puedes usar https://chat.mrgreen.sh/" : "Revisa tu clave, modelo y saldo.";
            throw new IOException("MrGreen devolvió HTTP " + reply.status() + ". " + hint);
        }
        return answer(reply.body(), lite);
    }

    static Reply send(HttpRequest request) throws Exception {
        var client = HttpClient.newBuilder().proxy(HttpClient.Builder.NO_PROXY)
                .followRedirects(HttpClient.Redirect.NEVER).connectTimeout(Duration.ofSeconds(15)).build();
        if (Thread.interrupted()) {
            client.shutdownNow();
            throw new InterruptedException();
        }
        var future = client.sendAsync(request, info -> new LimitedBody());
        try {
            // Keep the deadline active after headers, while the body is streaming.
            var response = future.get(TIMEOUT.toSeconds(), TimeUnit.SECONDS);
            return new Reply(response.statusCode(), response.body());
        } finally {
            future.cancel(true);
            client.shutdownNow();
        }
    }

    private static String answer(byte[] bytes, boolean lite) throws IOException {
        if (bytes.length > MAX_REPLY) throw new IOException("La respuesta de MrGreen supera el límite.");
        try {
            String json = StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(bytes)).toString();
            var document = JSON.fromJson(json, JsonObject.class);
            if (document.has("error") || "error".equals(text(document.get("type")))) {
                throw new IllegalArgumentException();
            }
            var message = lite ? document
                    : document.getAsJsonArray("choices").get(0).getAsJsonObject().getAsJsonObject("message");
            if (message.has("role") && !"assistant".equals(text(message.get("role")))) {
                throw new IllegalArgumentException();
            }
            var content = message.get("content");
            if (!lite && content.isJsonPrimitive()) return text(content);
            var answer = new StringJoiner("\n");
            for (JsonElement element : content.getAsJsonArray()) {
                var block = element.getAsJsonObject();
                if ("text".equals(text(block.get("type")))) answer.add(text(block.get("text")));
            }
            return answer.toString();
        } catch (RuntimeException malformed) {
            // JSON exceptions can quote part of the wire response.
            throw new IOException("La respuesta de MrGreen no contiene un mensaje válido.");
        }
    }

    private static String text(JsonElement element) {
        if (element == null) return "";
        if (!element.getAsJsonPrimitive().isString()) throw new IllegalArgumentException();
        return element.getAsString();
    }

    /** Limit bytes as they arrive, including responses without Content-Length. */
    static final class LimitedBody implements HttpResponse.BodySubscriber<byte[]> {
        private final HttpResponse.BodySubscriber<byte[]> target = HttpResponse.BodySubscribers.ofByteArray();
        private Flow.Subscription subscription;
        private int remaining = MAX_REPLY;

        @Override public CompletionStage<byte[]> getBody() { return target.getBody(); }
        @Override public void onSubscribe(Flow.Subscription stream) {
            subscription = stream;
            target.onSubscribe(stream);
        }
        @Override public void onError(Throwable error) { target.onError(error); }
        @Override public void onComplete() { target.onComplete(); }
        @Override public void onNext(List<ByteBuffer> chunks) {
            for (ByteBuffer chunk : chunks) {
                if (chunk.remaining() > remaining) {
                    subscription.cancel();
                    target.onError(new IOException("La respuesta supera el límite."));
                    return;
                }
                remaining -= chunk.remaining();
            }
            target.onNext(chunks);
        }
    }
}
