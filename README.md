<p align="center">
  <img src="docs/assets/banner.svg" width="100%" alt="BloodCode de MrGreen para Windows, Linux y macOS">
</p>

<p align="center">
  <strong>Español</strong> · <a href="docs/README.en.md">English</a> &nbsp; / &nbsp;
  <a href="#descargas"><strong>Descargar 0.7.0</strong></a> ·
  <a href="#mrgreen-cyber">Probar Cyber</a> ·
  <a href="#mcp-y-skills">Conectar MCP</a> ·
  <a href="CONTRIBUTING.md">Contribuir</a>
</p>

**BloodCode es un editor de código escrito en Blood, con agentes opcionales y herramientas de seguridad defensiva.** Puedes editar sin conexión, pedir pruebas para una función o convertir alertas en un borrador de triaje. Antes de enviar una consulta, revisas el texto, el destino y los permisos.

![BloodCode en Linux. El explorador, la función que clasifica alertas y el borrador del agente comparten la ventana.](docs/assets/desktop.png)

## Descargas

[**0.7.0 preliminar**](https://github.com/mrgreen-hq/bloodcode/releases/tag/v0.7.0) · [Sumas SHA-256](https://github.com/mrgreen-hq/bloodcode/releases/download/v0.7.0/SHA256SUMS) · [Notas de versión](docs/releases/0.7.0.md) · [Integración continua](https://github.com/mrgreen-hq/bloodcode/actions/workflows/ci.yml)

| Sistema | Descargar | Requisitos |
| --- | --- | --- |
| [Windows x64](docs/desktop.md#windows) | [**ZIP · 3,66 MB**](https://github.com/mrgreen-hq/bloodcode/releases/download/v0.7.0/BloodCode-0.7.0-windows-x64.zip) | Visual C++ x64. Incluye Tcl/Tk. |
| [Linux x64](docs/desktop.md#linux) | [**tar.gz · 0,59 MB**](https://github.com/mrgreen-hq/bloodcode/releases/download/v0.7.0/BloodCode-0.7.0-linux-x64.tar.gz) | Tk 8.6 y una sesión X11 o XWayland. |
| [macOS 15+](docs/macos.md) | [**ZIP · 1,91 MB**](https://github.com/mrgreen-hq/bloodcode/releases/download/v0.7.0/BloodCode-0.7.0-macos-arm64.zip) | Apple Silicon. |

Verifica la suma de tu descarga y extrae todo en una carpeta nueva. Abre `BloodCode.exe` en Windows, `./BloodCode/bloodcode` en Linux o `BloodCode.app` en macOS.

<details>
<summary><strong>Comprobar la descarga e instalar las dependencias de Linux</strong></summary>

En la carpeta de descarga, ejecuta el comando de tu sistema y compara el resultado con la línea del mismo archivo en <a href="https://github.com/mrgreen-hq/bloodcode/releases/download/v0.7.0/SHA256SUMS">SHA256SUMS</a>.

```powershell
Get-FileHash .\BloodCode-0.7.0-windows-x64.zip -Algorithm SHA256
```

```sh
# macOS
shasum -a 256 BloodCode-0.7.0-macos-arm64.zip

# Linux
sha256sum BloodCode-0.7.0-linux-x64.tar.gz

# Dependencias en Debian y Ubuntu
sudo apt install libtk8.6 fonts-dejavu-core xdg-utils curl
```

</details>

> [!IMPORTANT]
> La aplicación de macOS tiene firma local y todavía carece de notarización de Apple. El ejecutable de Windows está sin firmar. Si el sistema bloquea el paquete, puedes [compilar desde el código fuente](CONTRIBUTING.md#compilar-y-probar).

## Prueba con una función

En la captura, la prioridad de una alerta cambia al alcanzar los niveles 5, 8 y 12. Así puedes pedir una revisión de esos límites en tu propio proyecto.

1. Abre una carpeta de confianza, busca un archivo con <kbd>Ctrl</kbd> + <kbd>P</kbd> o <kbd>⌘</kbd> + <kbd>P</kbd> y selecciona la función.
2. Elige **MrGreen · API directa** o **Entorno → MrGreen** en macOS. Si ya usas una CLI, el panel **Agentes** admite Claude Code, Codex, OpenCode y Antigravity.
3. Activa **Adjuntar selección** y escribe la tarea.

   > Para cada umbral, prueba el valor anterior, el exacto y el siguiente. Indica qué resultado esperas y qué regresión detectaría cada prueba.

4. Pulsa **Ctrl+Intro** o **⌘↩**. Comprueba el mensaje y el destinatario antes de confirmar. Una CLI externa puede leer archivos con los permisos de tu cuenta.

### Modelos de MrGreen

| Modelo | API directa | Claude Code | Acceso |
| --- | --- | --- | --- |
| `mrgreen/lite` | Texto | Texto sin herramientas | Sin clave, pendiente de activación en el editor |
| `mrgreen/code` · `mrgreen/reason` | Consulta | Consulta o edición | Clave de API |
| `fast` · `pro` · `judge` · `capable` · `economy` con prefijo `mrgreen/` | Consulta | Usa la API directa | Clave de API |

El [chat web](https://chat.mrgreen.sh/) está disponible sin clave. BloodCode no reintenta consultas de Lite con un modelo de pago. Los demás modelos pueden generar cargos. [Consulta los destinos y el tratamiento de las claves](docs/mrgreen.md).

## MrGreen Cyber

**Prueba el triaje en un minuto, sin red ni clave.** BloodCode procesa exportaciones JSON de Wazuh, Elastic Security y Microsoft Sentinel. Para ver qué información recibe el agente, pega estos dos eventos ficticios de Wazuh en un documento y selecciónalos.

```json
[
  {"rule": {"level": 12}, "description": "Primer evento de prueba"},
  {"rule": {"level": 5}, "description": "Segundo evento de prueba"}
]
```

Abre **Agentes → MrGreen Cyber**. Elige **Wazuh**, **Triaje** y la referencia opcional `INC-42`. Activa el resumen de la selección y pulsa **Vista previa**.

<p align="center">
  <img src="docs/assets/mrgreen-cyber.png" width="620" alt="Vista previa local del caso INC-42 con dos alertas de Wazuh, una crítica y una media.">
</p>

El borrador muestra **una alerta crítica y una media**. Las descripciones originales quedan fuera. Puedes revisar el resumen sin enviarlo. Esta versión trabaja con exportaciones y no modifica incidentes en las plataformas.

### MCP y skills

En **MrGreen Cyber**, abre **Conectar por MCP** o **Conectar MCP** en macOS. Copia la entrada `mrgreen-cyber` en la configuración de tu cliente, conservando los demás servidores. El editor genera la ruta del ejecutable de tu instalación.

<details>
<summary><strong>Ejemplo para un cliente MCP local en Linux</strong></summary>

Este ejemplo supone que extrajiste BloodCode en `/opt`. Si vienes de 0.6.1, sustituye la invocación del JAR por el ejecutable nativo.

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

</details>

El servidor funciona por entrada y salida estándar. Ofrece la herramienta `bloodcode_alert_summary` y tres prompts. Los paquetes incluyen también las tres habilidades para clientes compatibles.

| Habilidad | Pregunta que ayuda a responder |
| --- | --- |
| [Triaje](desktop/cyber/skills/mrgreen-cyber-triage/SKILL.md) | ¿Qué conviene revisar primero y cuándo hay que escalar? |
| [Cronología](desktop/cyber/skills/mrgreen-cyber-timeline/SKILL.md) | ¿Qué hechos están confirmados y qué evidencia falta? |
| [Remediación](desktop/cyber/skills/mrgreen-cyber-remediation/SKILL.md) | ¿Cómo se prueba la corrección y se revierte si falla? |

Un cliente externo podría conservar o enviar los registros que le entregues. Para compartir solo los recuentos, genera primero el resumen dentro del editor. [Formatos, límites y privacidad de MCP](docs/security-harness.md).

## Qué incluye cada edición

Ambas interfaces usan Blood 0.0.28 y comparten los controles de archivos, modelos, Cyber y MCP.

| [Windows y Linux · Tcl/Tk](docs/desktop.md) | [macOS · AppKit](docs/macos.md) |
| --- | --- |
| Paneles ajustables, índice de hasta 50.000 archivos y resaltado del texto visible. | Grafo de código, flujos por etapas y gestión de servidores MCP externos. |
| Aviso de cambios en disco por pestaña y recarga. | Vista de cambios y comparación de archivos. |

[Arquitectura y distribución](docs/distribution.md) · [Compilar y probar](CONTRIBUTING.md) · [Historial](CHANGELOG.md) · [Informar de un fallo](https://github.com/mrgreen-hq/bloodcode/issues/new/choose) · [Comunicar una vulnerabilidad en privado](SECURITY.md)

## Licencia

El [uso personal no comercial](LICENSE) es gratuito. Las empresas, organizaciones y profesionales necesitan una [licencia comercial](mailto:hello@mrgreen.sh?subject=Licencia%20de%20BloodCode) para usar BloodCode en su actividad. El consumo de modelos se factura por separado. [Avisos de terceros](THIRD_PARTY_NOTICES.md).
