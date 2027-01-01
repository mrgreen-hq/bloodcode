<p align="center">
  <img src="docs/assets/banner.svg" alt="BloodCode de MrGreen. Editor para macOS, Windows y Linux" width="100%">
</p>

<p align="center">
  <a href="https://github.com/mrgreen-hq/bloodcode/actions/workflows/ci.yml"><img alt="Pruebas de BloodCode" src="https://github.com/mrgreen-hq/bloodcode/actions/workflows/ci.yml/badge.svg?event=pull_request"></a>
  <a href="https://github.com/mrgreen-hq/bloodcode/releases/tag/v0.7.0"><img alt="Versión preliminar 0.7.0" src="https://img.shields.io/badge/preliminar-v0.7.0-ff758b?labelColor=282d3d"></a>
  <a href="LICENSE"><img alt="Licencia de uso personal" src="https://img.shields.io/badge/licencia-uso_personal-7edac2?labelColor=282d3d"></a>
</p>

**BloodCode es un editor de código con agentes de IA opcionales.** Trabaja sin conexión, selecciona una función y pide a un agente que la explique, revise o proponga pruebas. Antes de enviar la tarea puedes revisar el texto, el destino y los permisos.

[Descargar](#descargas) · [MrGreen Cyber](#mrgreen-cyber) · [Primeros pasos](#prueba-con-una-función) · [Modelos](#modelos-de-mrgreen) · [Cambios](CHANGELOG.md) · [Contribuir](CONTRIBUTING.md) · [Seguridad](SECURITY.md)

## Descargas

**0.7.0 · Versión preliminar.** Elige tu plataforma y extrae el paquete completo. Windows y Linux estrenan una interfaz ligera con paneles ajustables y código nativo en Blood. Puedes usar el editor sin instalar ninguna herramienta de IA.

| Sistema | Paquete | Cómo iniciar |
| --- | --- | --- |
| Windows x64 · Visual C++ x64 | [Descargar ZIP](https://github.com/mrgreen-hq/bloodcode/releases/download/v0.7.0/BloodCode-0.7.0-windows-x64.zip) | Extraer todo y abrir `BloodCode\BloodCode.exe` |
| Linux x64 · Tk 8.6 | [Descargar tar.gz](https://github.com/mrgreen-hq/bloodcode/releases/download/v0.7.0/BloodCode-0.7.0-linux-x64.tar.gz) | Extraer y ejecutar `./BloodCode/bloodcode` |
| macOS 15+ · Apple Silicon | [Descargar ZIP](https://github.com/mrgreen-hq/bloodcode/releases/download/v0.7.0/BloodCode-0.7.0-macos-arm64.zip) | Abrir `BloodCode.app` |

En Debian o Ubuntu instala `sudo apt install libtk8.6 fonts-dejavu-core xdg-utils curl`. El ZIP de Windows incluye Tcl/Tk. Si vienes de 0.6.1, usa una carpeta nueva y [actualiza la configuración MCP](docs/security-harness.md#conectar-un-cliente-de-agentes-por-mcp) con la ruta del ejecutable.

Compara tu descarga con [SHA256SUMS](https://github.com/mrgreen-hq/bloodcode/releases/download/v0.7.0/SHA256SUMS) antes de abrirla. La aplicación de macOS tiene firma local sin notarización y el ejecutable de Windows carece de firma de editor. Si el sistema bloquea la aplicación, puedes [compilar desde el código fuente](CONTRIBUTING.md#compilar-y-probar).

![BloodCode 0.7.0 en Linux con el proyecto de ejemplo Centinela, una función seleccionada y la tarea preparada para el agente](docs/assets/desktop.png)

**Gana espacio para el código.** En Windows y Linux arrastra los separadores para ajustar los paneles. **Ctrl+B** alterna el explorador y **Ctrl+J** el panel de agentes. **Ctrl+L** lleva el cursor a la tarea. El explorador guarda un índice de nombres, y el resaltado se limita a la parte visible del documento.

## MrGreen Cyber

Abre **Agentes → MrGreen Cyber…** y elige **Triaje**, **Cronología** o **Remediación**. Puedes empezar con una guía sin datos o seleccionar una exportación JSON de Wazuh, Elastic Security o Microsoft Sentinel. BloodCode calcula los totales en tu equipo. El borrador incluye la tarea, la plataforma, la referencia opcional y los recuentos por gravedad. Tú decides si lo envías al agente.

<p align="center">
  <img src="docs/assets/mrgreen-cyber.png" width="680" alt="Vista previa de MrGreen Cyber en Linux con dos alertas ficticias de Wazuh, una crítica y una media.">
</p>

Los tres paquetes incluyen un servidor MCP local y tres habilidades para otros clientes de agentes. [Prueba un caso de ejemplo, consulta los formatos y conecta tu cliente](docs/security-harness.md).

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
| MrGreen Cyber, servidor MCP local y revisión de seguridad | Sí | Sí |
| Grafo de código, flujos por etapas y gestión de servidores MCP externos | Sí | Pendiente |
| Interfaz | Blood y AppKit | Blood y Tcl/Tk 8.6 |

Consulta el [manual de macOS](docs/macos.md), el de [Windows y Linux](docs/desktop.md) o el [contrato de los modelos](docs/mrgreen.md). Para proponer mejoras, usa las [plantillas de incidencias](https://github.com/mrgreen-hq/bloodcode/issues/new/choose) y la [guía de contribución](CONTRIBUTING.md).

## Licencia

El código es público. La [licencia de BloodCode](LICENSE) permite el **uso personal no comercial gratuito**. Las empresas, organizaciones y profesionales necesitan una licencia de pago para usarlo en su actividad. Escríbenos a [hello@mrgreen.sh](mailto:hello@mrgreen.sh?subject=Licencia%20de%20BloodCode) para solicitarla. Las tarifas de los modelos son independientes. Consulta también los [avisos de terceros](THIRD_PARTY_NOTICES.md).
