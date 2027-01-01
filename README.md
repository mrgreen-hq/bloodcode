<p align="center">
  <img src="docs/assets/banner.svg" alt="BloodCode de MrGreen. Editor para macOS, Windows y Linux" width="100%">
</p>

<p align="center">
  <a href="https://github.com/mrgreen-hq/bloodcode/actions/workflows/ci.yml"><img alt="Pruebas de BloodCode" src="https://github.com/mrgreen-hq/bloodcode/actions/workflows/ci.yml/badge.svg?event=pull_request"></a>
  <a href="https://github.com/mrgreen-hq/bloodcode/releases/tag/v0.6.0"><img alt="Versión preliminar 0.6.0" src="https://img.shields.io/badge/preliminar-v0.6.0-ff758b?labelColor=282d3d"></a>
  <a href="LICENSE"><img alt="Licencia de uso personal" src="https://img.shields.io/badge/licencia-uso_personal-7edac2?labelColor=282d3d"></a>
</p>

**BloodCode es un editor de código con agentes de IA opcionales.** Trabaja sin conexión, selecciona una función y pide a un agente que la explique, revise o proponga pruebas. Antes de enviar la tarea puedes revisar el texto, el destino y los permisos.

[Descargar](#descargas) · [Primeros pasos](#prueba-con-una-función) · [Modelos](#modelos-de-mrgreen) · [Cambios](CHANGELOG.md) · [Contribuir](CONTRIBUTING.md) · [Seguridad](SECURITY.md)

## Descargas

**0.6.0 · Versión preliminar.** Elige tu plataforma y extrae el paquete completo. Windows y Linux incluyen su propio entorno Java 21. Puedes usar el editor sin instalar ninguna herramienta de IA.

| Sistema | Paquete | Cómo iniciar |
| --- | --- | --- |
| Windows x64 | [Descargar ZIP](https://github.com/mrgreen-hq/bloodcode/releases/download/v0.6.0/BloodCode-0.6.0-windows-x64.zip) | Extraer todo y abrir `BloodCode\BloodCode.exe` |
| Linux x64 con escritorio | [Descargar tar.gz](https://github.com/mrgreen-hq/bloodcode/releases/download/v0.6.0/BloodCode-0.6.0-linux-x64.tar.gz) | Extraer y ejecutar `./BloodCode/bloodcode` |
| macOS 15+ · Apple Silicon | [Descargar ZIP](https://github.com/mrgreen-hq/bloodcode/releases/download/v0.6.0/BloodCode-0.6.0-macos-arm64.zip) | Abrir `BloodCode.app` |

Compara tu descarga con [SHA256SUMS](https://github.com/mrgreen-hq/bloodcode/releases/download/v0.6.0/SHA256SUMS) antes de abrirla. La aplicación de macOS tiene firma local sin notarización y el ejecutable de Windows carece de firma de editor. Si el sistema bloquea la aplicación, puedes [compilar desde el código fuente](CONTRIBUTING.md#compilar-y-probar).

![BloodCode 0.6.0 con un proyecto TypeScript de ejemplo, pestañas de código y una pregunta preparada en el panel de agentes](docs/assets/desktop.png)

## Prueba con una función

1. Abre una carpeta de confianza. Busca un archivo con **Ctrl+P** en Windows o Linux, o **⌘P** en macOS. Selecciona una función.
2. En **Agentes**, elige **Claude Code** y el modelo. Para trabajar sin instalar una CLI, elige **MrGreen · API directa** en Windows o Linux, o **Entorno → MrGreen** en macOS.
3. Activa **Adjuntar selección** y escribe «Propón tres pruebas para esta función. Incluye un caso límite y el resultado esperado».
4. Pulsa **Ctrl+Intro** o **⌘↩**. Comprueba el texto y el destinatario. Si quieres que el agente escriba en disco, guarda primero tu trabajo y revisa los cambios con Git después de la tarea.

## Modelos de MrGreen

| Modelo | API directa | Claude Code | Clave de MrGreen |
| --- | --- | --- | --- |
| `mrgreen/lite` | Texto | Texto, sin herramientas | Sin clave personal |
| `mrgreen/code`, `mrgreen/reason` | Consulta | Consulta o edición | Obligatoria |
| `mrgreen/fast`, `mrgreen/pro`, `mrgreen/judge`, `mrgreen/capable`, `mrgreen/economy` | Consulta | Usa la API directa | Obligatoria |

> **Lite está pendiente de activación en el servidor del editor.** Mientras tanto puedes [abrir el chat web sin clave](https://chat.mrgreen.sh/). El botón abre el navegador sin transferir tu tarea. BloodCode nunca sustituye Lite por un modelo de pago.

Los modelos de pago pueden generar consumo en tu cuenta. La clave se solicita por tarea en Windows y Linux. En macOS, la API directa permite mantener la conexión en memoria durante la sesión. Claude Code usa la configuración de MrGreen solo en el proceso de esa tarea. Puedes seguir usando tu propia cuenta de Claude, Codex, OpenCode o Antigravity. Elige ejecutables de confianza y evita incluir secretos en tus consultas.

## Qué incluye cada edición

| Función | [macOS](docs/macos.md) | [Windows y Linux](docs/desktop.md) |
| --- | --- | --- |
| Archivos locales, pestañas, búsqueda y resaltado | Sí | Sí |
| MrGreen y agentes de consola opcionales | Sí | Sí |
| Cambios de archivos por agentes | Vista de cambios y comparación | Aviso por pestaña y recarga |
| Grafo de código, flujos por etapas y servidores MCP del editor | Sí | Pendiente |
| Interfaz | Blood y AppKit | Java 21 y Swing |

Consulta el [manual de macOS](docs/macos.md), el de [Windows y Linux](docs/desktop.md) o el [contrato de los modelos](docs/mrgreen.md). Para proponer mejoras, usa las [plantillas de incidencias](https://github.com/mrgreen-hq/bloodcode/issues/new/choose) y la [guía de contribución](CONTRIBUTING.md).

## Licencia

El código es público. La [licencia de BloodCode](LICENSE) permite el **uso personal no comercial gratuito**. Las empresas, organizaciones y profesionales necesitan una licencia de pago para usarlo en su actividad. Escríbenos a [hello@mrgreen.sh](mailto:hello@mrgreen.sh?subject=Licencia%20de%20BloodCode) para solicitarla. Las tarifas de los modelos son independientes. Consulta también los [avisos de terceros](THIRD_PARTY_NOTICES.md).
