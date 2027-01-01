<p align="center">
  <img src="assets/banner.svg" alt="BloodCode by MrGreen" width="100%">
</p>

<p align="center">
  <a href="../README.md">Español</a> · <strong>English</strong> ·
  <a href="#download">Download</a> ·
  <a href="#try-mrgreen-cyber-offline">Try Cyber</a> ·
  <a href="#connect-an-mcp-client">MCP setup</a> ·
  <a href="../CONTRIBUTING.md">Contribute</a>
</p>

## BloodCode

**Edit code offline. Bring in an agent when you need a second pair of eyes.** Select a function, ask for tests, and review the destination, context and permissions before you send. You can also turn a security alert export into a triage brief without leaving the editor.

![BloodCode 0.7.0 on Linux with a selected function and a draft request for boundary tests](assets/desktop.png)

## Download

[**0.7.0 prerelease**](https://github.com/mrgreen-hq/bloodcode/releases/tag/v0.7.0) · [SHA256SUMS](https://github.com/mrgreen-hq/bloodcode/releases/download/v0.7.0/SHA256SUMS) · [Release notes](releases/0.7.0.md)

| Platform | Download | Requirements | Launch |
| --- | --- | --- | --- |
| Windows x64 | [ZIP · 3.66 MB](https://github.com/mrgreen-hq/bloodcode/releases/download/v0.7.0/BloodCode-0.7.0-windows-x64.zip) | Visual C++ x64 Redistributable | `BloodCode\BloodCode.exe` |
| Linux x64 | [tar.gz · 0.59 MB](https://github.com/mrgreen-hq/bloodcode/releases/download/v0.7.0/BloodCode-0.7.0-linux-x64.tar.gz) | Tk 8.6 and X11 or XWayland | `./BloodCode/bloodcode` |
| macOS 15+ | [ZIP · 1.91 MB](https://github.com/mrgreen-hq/bloodcode/releases/download/v0.7.0/BloodCode-0.7.0-macos-arm64.zip) | Apple Silicon | `BloodCode.app` |

Check the archive against the published SHA-256 sums, then extract it into a new folder. Keep the Windows DLLs and `lib` directory beside the executable. On Debian or Ubuntu, run `sudo apt install libtk8.6 fonts-dejavu-core xdg-utils curl`.

> The Windows executable is unsigned. The Mac app has an ad hoc signature and lacks Apple notarization. If your OS blocks the download, you can [build from source](../CONTRIBUTING.md#compilar-y-probar).

## Ask for a test

1. Open a trusted project. Press **Ctrl+P** on Windows or Linux, or **⌘P** on macOS. Find a file and select a function.
2. Choose **Claude Code**, **Codex**, **OpenCode** or **Antigravity** under **Agentes**. To use MrGreen without a CLI, choose **MrGreen · API directa** on Windows or Linux, or **Entorno → MrGreen** on macOS.
3. Enable **Adjuntar selección** and ask *“Which input would expose an off-by-one error here? Write a test and explain the expected result.”*
4. Press **Ctrl+Enter** or **⌘↩**. Review the request before confirming. An external CLI runs with your account’s permissions and may read project files independently.

**Model access.** The keyless `mrgreen/lite` route in the editor is pending activation. [Web chat](https://chat.mrgreen.sh/) is available without a key. All other MrGreen models require an API key and may incur charges. [Model and client compatibility](mrgreen.md)

## Try MrGreen Cyber offline

BloodCode can summarize JSON exports from **Wazuh**, **Elastic Security** and **Microsoft Sentinel**. Try it with two fictional Wazuh alerts. You can complete this example without a model, an API key or a live security account.

```json
[
  {"rule": {"level": 12}},
  {"rule": {"level": 5}}
]
```

Select the JSON in the editor. Open **Agentes → MrGreen Cyber**, choose **Wazuh** and **Triaje**, enable the selection summary and click **Vista previa**. Expect **one critical** and **one medium** alert. The draft includes severity counts and omits the raw records. Sending it to an agent takes a separate confirmation.

<p align="center">
  <img src="assets/mrgreen-cyber.png" width="620" alt="Local preview showing two Wazuh alerts, one critical and one medium">
</p>

## Connect an MCP client

Open **MrGreen Cyber → Conectar por MCP** (**Conectar MCP** on macOS) to copy the configuration for your installation. Merge the entry into your client’s existing `mcpServers` object. This Linux example assumes you extracted the app under `/opt`.

```json
{
  "mcpServers": {
    "mrgreen-cyber": {
      "command": "/opt/BloodCode/bloodcode",
      "args": ["--cyber-mcp"]
    }
  }
}
```

The server runs over standard input and output. It exposes `bloodcode_alert_summary` and three prompts for triage, timelines and remediation. If you used the 0.6.1 JAR, replace that command with the native executable. [Supported formats, skills and client privacy](security-harness.md)

## Developer resources

BloodCode uses Blood 0.0.28 with [Tcl/Tk on Windows and Linux](desktop.md) and [AppKit on macOS](macos.md). The code graph, multi-stage workflows and external MCP server management are currently exclusive to macOS. The interface and detailed guides are in Spanish.

[Architecture](distribution.md) · [Build and test](../CONTRIBUTING.md#compilar-y-probar) · [Report a bug](https://github.com/mrgreen-hq/bloodcode/issues/new/choose) · [Report a security issue privately](../SECURITY.md) · [Changelog](../CHANGELOG.md)

## License

BloodCode is [free for personal, noncommercial use](../LICENSE). Organizations and anyone using it professionally need a [paid commercial license](mailto:hello@mrgreen.sh?subject=BloodCode%20commercial%20license). Model fees are separate. [Third-party notices](../THIRD_PARTY_NOTICES.md)
