# Arquitectura de BloodCode

Puedes abrir, buscar y guardar texto sin configurar un agente. Al confirmar una tarea interviene el proveedor de una API o un programa de línea de comandos (CLI). También hay un modo independiente en el que un cliente MCP inicia BloodCode sin abrir ventanas. Consulta los [límites de confianza](threat-model.md) antes de cambiar qué datos pasan de un actor a otro.

## Dos entradas y un núcleo común

- **macOS.** [main.blood](../src/main.blood) recibe carpetas y archivos, organiza las ventanas y procesa los eventos de AppKit. Cada ventana tiene su [estado y documentos](../src/model.blood) y su [panel de agentes](../src/hub.blood). [cocoa.blood](../src/cocoa.blood) expone el servicio `Mac` mediante la biblioteca de ejecución de Objective-C. [package.blood](../package.blood) declara los símbolos y enlaza AppKit y Foundation.
- **Windows y Linux.** [main.blood](../desktop/native/main.blood) acepta una carpeta inicial y procesa los eventos de [shell.tcl](../desktop/native/shell.tcl). [window.blood](../desktop/native/window.blood) mantiene los documentos y llama al servicio `Tk`. El [puente en C](../desktop/native/bridge.c) carga Tcl/Tk 8.6, convierte texto y ejecuta las vistas que [build.py](../desktop/build.py) incrusta en `view.h`. En Windows carga las DLL del paquete. Linux necesita las bibliotecas del sistema. Las vistas emiten acciones con `emit`. Los comandos que Blood envía al intérprete son literales y sus datos viajan en las variables `bcA` a `bcD`.
- **Ambas entradas.** Con el único argumento `--cyber-mcp` pasan directamente a [cyber_stdio](../src/cyber_mcp.blood). El cliente entrega JSON-RPC por la entrada estándar y recibe por la salida estándar recuentos o borradores. El servidor procesa los datos que recibe sin abrir archivos del proyecto ni escuchar en un puerto. El [contrato de Cyber](security-harness.md#conectar-un-cliente-de-agentes-por-mcp) detalla las operaciones.

### Reglas de dependencia

Los archivos Blood comparten `namespace bloodcode`. La lista `SHARED` de [build.py](../desktop/build.py) determina qué archivos de `src/` se compilan también con Tk. Cada interfaz puede usar el núcleo y sus propios adaptadores. Mantén las llamadas a la interfaz, la red y los procesos fuera de los siete archivos comunes.

| Archivo común | Responsabilidad y dependencias permitidas |
| --- | --- |
| [lex](../src/lex.blood) | Calcula rangos de color en unidades UTF-16 a partir de texto en memoria. |
| [disk](../src/disk.blood) | Lee y guarda archivos mediante `std.sys.Fs`. Separa el texto de su formato en disco. |
| [agent_safety](../src/agent_safety.blood) | Detecta patrones de riesgo en texto y nombres de archivo sin abrirlos. |
| [cyber_tools](../src/cyber_tools.blood) | Consulta el detector de riesgos, resume alertas y compone borradores en memoria. |
| [cyber_mcp](../src/cyber_mcp.blood) | Delega en Cyber y usa únicamente `std.sys.Stdio` para el intercambio de mensajes. |
| [mrgreen](../src/mrgreen.blood) y [transport](../src/transport.blood) | Definen el catálogo y las rutas. Preparan argumentos y configuración de curl e interpretan respuestas. Cada edición aporta su función pura `arguments` para las CLI. |

[check.py](../scripts/check.py) comprueba las [declaraciones de servicios](../scripts/layers.py) de estos archivos, incluidas las excepciones para las pruebas. No hay importaciones entre archivos que permitan deducir un grafo completo. Revisa también las llamadas indirectas y compila ambas ediciones si cambias el núcleo.

## Qué entra y sale del editor

### Archivos y estado local

Los exploradores de [macOS](../src/index.blood) y [Tk](../desktop/native/explorer.blood) indexan nombres relativos con un límite de 50 000 archivos. El editor abre documentos UTF-8 de hasta 8 MiB y guarda el texto o una copia a petición de la persona. macOS admite archivos sueltos. [files.blood](../desktop/native/files.blood) restringe las rutas de Tk al proyecto y usa un archivo temporal para crear documentos nuevos.

En macOS, la [búsqueda](../src/project_search.blood), el [grafo](../src/codemap.blood) y la [comparación de cambios](../src/changes.blood) pueden leer contenido de archivos indexados aunque no estén abiertos. La [detección del entorno](../src/discovery.blood) y el [inventario de extensiones](../src/plugins.blood) examinan nombres y metadatos en el proyecto, la carpeta de usuario y ubicaciones de instalación. Las ventanas comparten el registro de servidores MCP. En ambas interfaces, copiar la configuración de Cyber al portapapeles incluye la ruta al ejecutable.

### Solicitudes de red

La API directa ejecuta `curl --disable --config -` y le entrega la configuración por la entrada estándar. La solicitud incluye el modelo, la tarea y su contexto. Si el perfil requiere una clave, curl la envía en una cabecera. [connect.blood](../src/connect.blood), [mrgreen.blood](../src/mrgreen.blood) y [transport.blood](../src/transport.blood) definen los destinos. Los perfiles siguientes describen rutas admitidas en el código. Su disponibilidad depende de cada servicio.

| Edición y perfil | Destino |
| --- | --- |
| Todas, MrGreen con clave | `https://api.mrgreen.sh/v1/chat/completions` |
| Todas, MrGreen Lite sin clave | `https://chat.mrgreen.sh/api/bloodcode/v1/messages` |
| macOS, OpenAI, OpenRouter y Gemini | `https://api.openai.com/v1`, `https://openrouter.ai/api/v1` y `https://generativelanguage.googleapis.com/v1beta/openai`, con el sufijo `/chat/completions` |
| macOS, Anthropic | `https://api.anthropic.com/v1/messages` |
| macOS, Ollama y LM Studio | Bases locales editables, inicialmente `http://127.0.0.1:11434/v1` y `http://127.0.0.1:1234/v1`. Se añade `/chat/completions`. La [consulta de modelos](../src/local_models.blood) pide `/models` en una base local sin enviar la clave. |
| macOS, perfiles compatibles | Base elegida por la persona más `/chat/completions` o `/messages`. Los destinos remotos requieren HTTPS y clave. HTTP se limita a `localhost`, `127.0.0.1` y `[::1]`. |

[AppKit](../src/sessions.blood) añade la ruta relativa del documento en foco si está en el proyecto, salvo en Cyber. Puede incluir la selección. Los borradores también pueden incorporar [rutas del grafo](../src/graph.blood) y [respuestas previas](../src/handoff.blood). En los [flujos por fases](../src/flowjobs.blood), cada envío requiere confirmación y puede incluir respuestas y nombres de archivos modificados.

Con [lectura autorizada](../src/api_agent.blood), la API puede pedir líneas o búsquedas en una copia del documento activo, incluidos los cambios sin guardar. La tarea admite hasta cuatro solicitudes en total. La conexión y su clave se mantienen en memoria por ventana. La [lectura](../src/reader.blood) carece de comandos y escritura. Lite y Cyber excluyen esa herramienta. En [Tk](../desktop/native/main.blood), adjuntar una selección añade el texto y la ruta relativa. En Tk la clave de pago de MrGreen se pide por tarea. Cyber bloquea los adjuntos y la edición en ambas interfaces.

La opción de chat web abre `https://chat.mrgreen.sh/` en el navegador mediante [NSWorkspace](../src/green_dialog.blood), [explorer.exe o xdg-open](../desktop/native/shell.tcl). Solo entrega la URL.

### Procesos externos

- [macOS](../src/providers.blood) y [Tk](../desktop/native/agents.blood) permiten elegir Claude Code, OpenCode, Antigravity (`agy`) y Codex. Las tareas de CLI se ejecutan en el proyecto. El texto viaja como argumento. El programa puede leer archivos, usar complementos y comunicarse con los destinos de su propia configuración. En macOS también se puede consultar su versión.
- Claude Code con el [perfil MrGreen](mrgreen.md) recibe un entorno específico y usa Messages. Para Code y Reason la base es `https://api.mrgreen.sh` y para Lite es `https://chat.mrgreen.sh/api/bloodcode`. El perfil excluye los servidores del registro del editor. En macOS las demás CLI y Claude Code sin el perfil MrGreen pueden heredar el entorno del editor. [runner.blood](../src/runner.blood) usa archivos temporales privados sin nombre para las capturas y la entrada de curl. En Tk el adaptador selecciona las variables que recibe cada agente y escribe una política JSON temporal para OpenCode.
- El [registro MCP de macOS](../src/mcp.blood) guarda nombres, comandos o URL, argumentos y estado en `servers.json` dentro de la carpeta de BloodCode en Application Support. Las tareas de edición compatibles pueden pasar servidores activos a Claude Code y OpenCode por archivos `run-*.json` temporales o a Codex por argumentos. La CLI gestiona la conexión a los ejecutables indicados o a las URL HTTPS o HTTP local. Este registro es independiente del servidor de Cyber.

## Compilación y distribución

Quien compila usa [macos.sh](../scripts/macos.sh) o [toolchain.py](../desktop/toolchain.py) para obtener Blood de GitHub y, en Windows, Tcl/Tk de Python.org. Descargan con curl y verifican SHA-256 antes de extraer los archivos con tar o, para el instalador de Windows, msiexec. [build.sh](../build.sh) y [build.py](../desktop/build.py) invocan Blood en modo sin conexión. En Linux, el [CI](../.github/workflows/ci.yml) instala las herramientas con apt y ejecuta las pruebas de las vistas con Xvfb y `wish8.6`. En macOS se comprueba la aplicación con `codesign` y se empaqueta con `ditto`.

El [empaquetado portátil](../desktop/package.py) y el script de macOS escriben en `build/dist/`. [security.py](../scripts/security.py) deja comprobantes locales en `build/security/`. En una [entrega](distribution.md), [release.py](../scripts/release.py) usa Git y la CLI de GitHub para verificar el origen de los paquetes y promover los artefactos del CI.
