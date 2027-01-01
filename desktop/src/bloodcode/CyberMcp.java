package bloodcode;

import com.google.gson.*;
import com.google.gson.stream.JsonReader;
import com.google.gson.stream.JsonToken;
import java.io.*;
import java.net.URISyntaxException;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.util.List;
import java.util.Set;

/** Local MCP over stdio. Nothing in a request is interpreted as a path, command or URL. */
final class CyberMcp {
    static final int MAX_FRAME = 262_144;
    private static final List<String> SKILLS = List.of("triage", "timeline", "remediation");
    private static final String TOOL = "bloodcode_alert_summary";
    private static final Gson JSON = new GsonBuilder().serializeNulls().create();
    private int phase;

    static String config() {
        try {
            Path jar = Path.of(CyberMcp.class.getProtectionDomain().getCodeSource().getLocation().toURI());
            Path executable = Path.of(System.getProperty("java.home"), "bin",
                    File.separatorChar == '\\' ? "java.exe" : "java");
            return JSON.toJson(java.util.Map.of("mcpServers", java.util.Map.of("mrgreen-cyber",
                    java.util.Map.of("command", executable.toString(), "args", List.of("-jar", jar.toString(), "--cyber-mcp")))));
        } catch (URISyntaxException e) {
            throw new IllegalStateException("No se encontró el editor.");
        }
    }

    private static JsonObject object(String text) {
        return JsonParser.parseString(text).getAsJsonObject();
    }

    private static JsonObject result(JsonElement id, JsonObject data) {
        JsonObject message = new JsonObject();
        message.addProperty("jsonrpc", "2.0");
        message.add("id", id);
        message.add("result", data);
        return message;
    }

    private static JsonObject error(JsonElement id, int code) {
        JsonObject message = new JsonObject();
        message.addProperty("jsonrpc", "2.0");
        message.add("id", id);
        JsonObject error = new JsonObject();
        error.addProperty("code", code);
        error.addProperty("message", switch (code) {
            case -32700 -> "Invalid JSON";
            case -32600 -> "Invalid request";
            case -32601 -> "Unknown method";
            case -32002 -> "Not initialized";
            default -> "Invalid parameters";
        });
        message.add("error", error);
        return message;
    }

    private static String text(JsonObject data, String name) {
        JsonElement field = data.get(name);
        if (field == null) return "";
        if (!field.isJsonPrimitive() || !field.getAsJsonPrimitive().isString()) throw new IllegalArgumentException();
        return field.getAsString();
    }

    private static JsonObject fields(JsonObject parent, String name) {
        if (!parent.has(name)) return new JsonObject();
        if (!parent.get(name).isJsonObject()) throw new IllegalArgumentException();
        return parent.getAsJsonObject(name);
    }

    // Reject duplicate object keys, malformed frames and excessively nested input before dispatch.
    private static void inspect(JsonReader reader, int level) throws IOException {
        if (level > 16) throw new IllegalArgumentException();
        switch (reader.peek()) {
            case BEGIN_OBJECT -> {
                Set<String> keys = new java.util.HashSet<>();
                reader.beginObject();
                while (reader.hasNext()) {
                    if (!keys.add(CyberTools.checked(reader.nextName()))) throw new IllegalArgumentException();
                    inspect(reader, level + 1);
                }
                reader.endObject();
            }
            case BEGIN_ARRAY -> {
                reader.beginArray();
                while (reader.hasNext()) inspect(reader, level + 1);
                reader.endArray();
            }
            case STRING -> CyberTools.checked(reader.nextString());
            default -> reader.skipValue();
        }
    }

    private static JsonObject prompts() {
        JsonArray items = new JsonArray();
        for (String skill : SKILLS) {
            JsonObject item = object("""
                    {"arguments":[{"name":"platform","description":"wazuh, elastic, sentinel","required":true},
                    {"name":"caseId","description":"Referencia sin datos personales"},
                    {"name":"alerts","description":"Exportación JSON como texto"}]}""");
            item.addProperty("name", "bloodcode_" + skill);
            item.addProperty("description", switch (skill) {
                case "triage" -> "Triaje defensivo de alertas";
                case "timeline" -> "Preparar una cronología de incidente";
                default -> "Plan de remediación y verificación";
            });
            items.add(item);
        }
        JsonObject response = new JsonObject();
        response.add("prompts", items);
        return response;
    }

    private JsonObject handle(String line) {
        JsonObject request;
        try (JsonReader reader = new JsonReader(new StringReader(line))) {
            reader.setStrictness(Strictness.STRICT);
            reader.setNestingLimit(16);
            inspect(reader, 0);
            if (reader.peek() != JsonToken.END_DOCUMENT) return error(null, -32700);
            JsonElement parsed = JsonParser.parseString(line);
            if (!parsed.isJsonObject()) return error(null, -32600);
            request = parsed.getAsJsonObject();
        } catch (RuntimeException | IOException e) {
            return error(null, -32700);
        }
        JsonElement id = request.get("id");
        if (id != null && (!id.isJsonPrimitive() || id.getAsJsonPrimitive().isBoolean()
                || (id.getAsJsonPrimitive().isNumber() && !id.getAsString().matches("-?[0-9]{1,18}"))
                || id.getAsString().getBytes(StandardCharsets.UTF_8).length > 128)) return error(null, -32600);
        try {
            String method = text(request, "method");
            if (!"2.0".equals(text(request, "jsonrpc")) || method.isEmpty()) return error(null, -32600);
            if (id == null) {
                if (phase == 1 && method.equals("notifications/initialized")) phase = 2;
                return null;
            }
            JsonObject params = fields(request, "params");
            if (method.equals("ping")) return result(id, new JsonObject());
            if (method.equals("initialize")) {
                String protocol = text(params, "protocolVersion");
                if (phase != 0 || protocol.isEmpty()) return error(id, -32602);
                if (!Set.of("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05").contains(protocol)) {
                    protocol = "2025-11-25";
                }
                JsonObject hello = object("""
                        {"capabilities":{"tools":{},"prompts":{}},"serverInfo":{"name":"mrgreen-cyber"}}""");
                hello.getAsJsonObject("serverInfo").addProperty("version",
                        CyberMcp.class.getPackage().getImplementationVersion());
                hello.addProperty("protocolVersion", protocol);
                phase = 1;
                return result(id, hello);
            }
            if (phase != 2) return error(id, -32002);
            if (method.equals("tools/list")) return result(id, object("""
                    {"tools":[{"name":"bloodcode_alert_summary","description":"Cuenta alertas por severidad en JSON local.",
                    "annotations":{"readOnlyHint":true,"destructiveHint":false,"openWorldHint":false,"idempotentHint":true},
                    "inputSchema":{"type":"object","properties":{"platform":{"type":"string","enum":["wazuh","elastic","sentinel"]},
                    "alerts":{"type":"string","description":"Exportación JSON como texto, de 1 a 200 alertas"}},
                    "required":["platform","alerts"],"additionalProperties":false}}]}"""));
            if (method.equals("prompts/list")) return result(id, prompts());
            if (!method.equals("tools/call") && !method.equals("prompts/get")) return error(id, -32601);
            String name = text(params, "name");
            JsonObject args = fields(params, "arguments");
            String platform = text(args, "platform");
            String alerts = text(args, "alerts");
            if (method.equals("tools/call")) {
                if (!TOOL.equals(name) || !args.keySet().equals(Set.of("platform", "alerts"))) return error(id, -32602);
                JsonObject response = object("""
                        {"content":[{"type":"text"}],"isError":false}""");
                String summary;
                try {
                    summary = CyberTools.summary(platform, alerts);
                } catch (IllegalArgumentException invalid) {
                    response.addProperty("isError", true);
                    summary = "Revisa la plataforma y los datos de entrada.";
                }
                response.getAsJsonArray("content").get(0).getAsJsonObject().addProperty("text", summary);
                return result(id, response);
            }
            if (!name.startsWith("bloodcode_") || !SKILLS.contains(name.substring(10))
                    || !Set.of("platform", "alerts", "caseId").containsAll(args.keySet())) return error(id, -32602);
            String draft = CyberTools.draft(name.substring(10), text(args, "caseId"), platform, alerts);
            JsonObject response = object("""
                    {"messages":[{"role":"user","content":{"type":"text"}}]}""");
            response.getAsJsonArray("messages").get(0).getAsJsonObject().getAsJsonObject("content")
                    .addProperty("text", draft);
            return result(id, response);
        } catch (IllegalArgumentException | IllegalStateException invalid) {
            return error(id, -32602);
        }
    }

    static void serve(InputStream input, OutputStream output) throws IOException {
        CyberMcp server = new CyberMcp();
        BufferedInputStream in = new BufferedInputStream(input);
        ByteArrayOutputStream frame = new ByteArrayOutputStream();
        for (int b; (b = in.read()) != -1;) {
            if (b != '\n') {
                if (frame.size() < MAX_FRAME + 1) frame.write(b);
                continue;
            }
            JsonObject reply;
            try {
                reply = frame.size() > MAX_FRAME ? error(null, -32700)
                        : server.handle(StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(frame.toByteArray())).toString());
            } catch (java.nio.charset.CharacterCodingException e) {
                reply = error(null, -32700);
            }
            frame.reset();
            if (reply != null) {
                output.write((JSON.toJson(reply) + "\n").getBytes(StandardCharsets.UTF_8));
                output.flush();
            }
        }
    }
}
