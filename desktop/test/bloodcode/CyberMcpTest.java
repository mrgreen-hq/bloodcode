package bloodcode;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;

public final class CyberMcpTest {
    public static void main(String[] args) throws Exception {
        String requests = """
                {"jsonrpc":"2.0","method":"initialize","id":"test","params":{"protocolVersion":"2025-06-18"}}
                {"jsonrpc":"2.0","method":"tools/list","id":2}
                {"jsonrpc":"2.0","method":"notifications/initialized"}
                {"jsonrpc":"2.0","method":"tools/call","id":3,"params":{"name":"bloodcode_alert_summary","arguments":{"platform":"wazuh","alerts":"[]","path":"REDACTME"}}}
                {"jsonrpc":"2.0","method":"prompts/get","id":4,"params":{"name":"bloodcode_triage","arguments":{"platform":"sentinel"}}}
                {"jsonrpc":"2.0","method":"ping","id":5,"id":6}
                {"jsonrpc":"2.0","method":"ping","id":7,"nested":{"id":"\\udfff"}}
                {"jsonrpc":"2.0","method":"initialize","id":8,"params":{"protocolVersion":"2025-11-25"}}
                """;
        var input = new ByteArrayOutputStream();
        input.write(requests.getBytes(StandardCharsets.UTF_8));
        input.write(new byte[] {(byte) 0x80, '\n'});
        input.write("a".repeat(CyberMcp.MAX_FRAME + 1).getBytes(StandardCharsets.UTF_8));
        input.write("\n{\"jsonrpc\":\"2.0\",\"method\":\"ping\",\"id\":9}\n".getBytes(StandardCharsets.UTF_8));
        var output = new ByteArrayOutputStream();
        CyberMcp.serve(new ByteArrayInputStream(input.toByteArray()), output);
        String lines = output.toString(StandardCharsets.UTF_8);
        assert !lines.contains("REDACTME");
        JsonObject[] replies = lines.lines().map(line -> JsonParser.parseString(line).getAsJsonObject())
                .toArray(JsonObject[]::new);
        assert replies.length == 10;
        assert replies[0].get("id").getAsString().equals("test");
        assert replies[0].getAsJsonObject("result").get("protocolVersion").getAsString().equals("2025-06-18");
        assert error(replies[1]) == -32002;
        assert error(replies[2]) == -32602;
        assert replies[3].getAsJsonObject("result").toString().contains("Sin alertas adjuntas");
        for (int index : new int[] {4, 5, 7, 8}) {
            assert error(replies[index]) == -32700 && replies[index].get("id").isJsonNull();
        }
        assert error(replies[6]) == -32602;
        assert replies[9].get("id").getAsInt() == 9 && replies[9].has("result");
        System.out.println("CyberMcpTest OK");
    }

    private static int error(JsonObject reply) {
        return reply.getAsJsonObject("error").get("code").getAsInt();
    }
}
