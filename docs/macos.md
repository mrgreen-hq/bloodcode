# BloodCode para macOS

Editor de código para macOS 15 o posterior en Apple Silicon. La aplicación está escrita en Blood 0.0.28. Usa AppKit y Foundation mediante funciones tipadas del runtime de Objective-C. El ejecutable enlaza solo con bibliotecas del sistema. El editor funciona sin conexión y sin instalar clientes de IA.

## Orientarse en la ventana

En la [interfaz en desarrollo](../README.md#macos), la barra inferior indica el total de líneas o cuántas abarca la selección. El margen destaca el número de línea y se ensancha al aumentar el tamaño del texto. La pestaña activa conserva la marca coral y el panel de agentes señala el cliente seleccionado.

Pulsa **⇧⌘P** y recorre los comandos con **↑** y **↓**. La fila resaltada indica qué ejecutarás con **Intro**. Los atajos aparecen junto a cada comando. Prueba **Ir a símbolo** en [Centinela](examples/centinela/README.md) y busca `resumir` en `src/alertas.py`. El panel del agente reconoce Python por el `main.py` de la raíz aunque el ejemplo no tenga un manifiesto de dependencias.

## MrGreen en dos pasos

1. Abre una carpeta con **⇧⌘O**. En **Agentes → Claude Code**, despliega **Modelo** y elige `mrgreen/lite`, `mrgreen/code` o `mrgreen/reason`. También puedes escribir tu modelo habitual de Claude o dejar el campo vacío para usar su configuración normal.
2. Escribe una tarea y pulsa **⌘↩**. Revisa el modelo, el destino y el ejecutable. Para Code y Reason introduce tu clave de MrGreen en el campo protegido de la confirmación. Lite funciona en modo de consulta sin clave personal.

**Disponibilidad de Lite.** La consulta dentro del editor necesita que el servidor de chat tenga activa la ruta para BloodCode. Si todavía no está disponible, elige **Abrir chat web** en la confirmación de Claude Code para usar [Lite sin clave](https://chat.mrgreen.sh/). Esa opción abre el navegador sin copiar ni enviar la tarea.

Para trabajar sin instalar Claude Code abre **Entorno → MrGreen** con **⇧⌘I**. Selecciona el modelo y pulsa **Usar conexión**. En este perfil la clave dura hasta que desconectes, sustituyas la conexión o cierres la ventana. El selector del modelo está en **Entorno** para evitar reutilizar una credencial al cambiar de destino.

| Modelo | Claude Code | API directa | Clave de MrGreen |
| --- | --- | --- | --- |
| `mrgreen/lite` | Texto y selección | Texto y selección | Sin clave, sujeto a la cuota del chat |
| `mrgreen/code`, `mrgreen/reason` | Análisis y edición con confirmación | Análisis y lectura opcional | Obligatoria |
| `mrgreen/fast`, `mrgreen/pro`, `mrgreen/judge`, `mrgreen/capable`, `mrgreen/economy` | Usa la API directa | Análisis y lectura opcional | Obligatoria |

La integración forma parte del adaptador de Claude Code en BloodCode. No modifica la configuración global de Claude. [Rutas, privacidad y pruebas](mrgreen.md) · [Catálogo de MrGreen](https://docs.mrgreen.sh/#models)

## Verificar la descarga

Antes de abrir el paquete, entra en la carpeta de descarga desde Terminal y ejecuta este comando para la versión 0.7.0.

```sh
shasum -a 256 BloodCode-0.7.0-macos-arm64.zip
```

Compara la suma completa con la línea de ese mismo archivo en [SHA256SUMS](https://github.com/mrgreen-hq/bloodcode/releases/download/v0.7.0/SHA256SUMS). Si difieren, descarta la descarga.

## Primeros pasos

1. Descomprime el ZIP para arm64 y abre **BloodCode.app**. Si prefieres, mueve la aplicación a Aplicaciones. La firma es local ad hoc, sin notarización de Apple. Si macOS no acepta la descarga, puedes [compilar el código fuente](#compilar-y-probar) del repositorio.
2. Pulsa **⇧⌘O** y elige una carpeta de confianza. Usa **⌘P** para buscar y abrir un archivo. El ejemplo de inicio es editable.
3. Elige un cliente en **Agentes**. El estetoscopio ejecuta únicamente `--version` en la CLI elegida. «Detectado» indica que se encontró un ejecutable. «CLI verificada» indica que el comando de versión terminó correctamente. Ninguna de esas comprobaciones valida la cuenta.
4. Deja el modelo vacío para respetar el predeterminado de la CLI o escribe el identificador que acepta ese cliente. El botón de ajustes guarda el modelo y permite cambiar o volver a detectar el ejecutable. Selecciona solo binarios de confianza. Para los modelos habituales, configura tu cuenta en el propio cliente antes de iniciar tareas.
5. Pulsa **⌘L**. Escribe una tarea o usa *Explicar*, *Revisar* o *Pruebas*. Un ejemplo útil es «Encuentra el origen de una posible pérdida de datos al guardar y propone una prueba de regresión». Pulsa **⌘↩** y revisa el diálogo. Las sugerencias solo rellenan el texto.
6. Para una segunda opinión, elige una tarea terminada con una respuesta disponible y pulsa **⇧⌘J**. Selecciona otro cliente disponible. Revisa el borrador antes de enviarlo. La salida transferida se limita a 32 kB y se añade al final del texto previo.
7. Para modificar archivos, guarda el trabajo pendiente, usa un repositorio con respaldo y activa **Permitir edición**. El cliente puede escribir directamente en disco. Pulsa **⇧⌘K** para ver los cambios durante la última edición del proyecto y selecciona un archivo. Si ya estaba abierto, su pestaña conserva el texto anterior hasta que recargues. Compara con **⇧⌘D** y recarga con **⇧⌘R**. La vista de cambios no revierte escrituras.

## MrGreen Cyber

En **Agentes → MrGreen Cyber…** (**⌥⌘U**) prepara un triaje, una cronología o un plan de remediación. Selecciona una exportación JSON de Wazuh, Elastic Security o Microsoft Sentinel para obtener recuentos locales. Revisa la vista previa antes de reemplazar tu tarea. Para volver a adjuntar archivos o permitir cambios, sal del modo Cyber.

El [manual de MrGreen Cyber](security-harness.md) incluye un caso ficticio, los formatos aceptados, la conexión de clientes por MCP y las habilidades que acompañan a la aplicación.

## Revisar una tarea antes de compartirla

1. Elige el agente y escribe una tarea. Si activas **Adjuntar selección**, revisa el fragmento. Con una API compatible, **Leer archivo** permite además consultar el documento activo, incluidos los cambios sin guardar.
2. Pulsa el escudo de **Actividad** o abre **Agentes → Revisión de seguridad…** con **⇧⌘U**. Comprueba el modelo, el destino, la forma de autenticación, los permisos solicitados, la inclusión de la selección y el tamaño del mensaje. Esta comprobación local funciona sin enviar la tarea ni ejecutar la CLI.
3. Si aparece un bloqueo, elimina los datos sensibles del borrador, cambia de archivo o desactiva las casillas correspondientes. Aunque desactives ambas, el mensaje puede incluir la ruta relativa del archivo activo. **Cerrar** conserva el borrador.
4. Si quieres pedir una revisión de permisos y manejo de credenciales, elige **Añadir al borrador**. BloodCode conserva el texto anterior y el estado de **Adjuntar selección**, y desactiva **Permitir edición** o **Leer archivo**, según el agente. Revisa de nuevo la tarea modificada. Para enviarla usa **⌘↩** y confirma el destino.

Los [controles locales](../SECURITY.md) también se aplican al enviar. Una lectura autorizada por API puede hacer que se bloquee la siguiente solicitud si el fragmento obtenido contiene una posible credencial. Los mensajes anteriores ya enviados siguen en manos del proveedor. Una CLI puede acceder por su cuenta a otros archivos con los permisos de tu usuario.

## Pestañas de documentos y proyectos

Las pestañas de archivos conservan selección, desplazamiento y deshacer. Usa la chincheta para fijar el documento activo al principio. Puedes moverlo dentro del grupo de fijados o de los demás. **Archivo → Cerrar las otras pestañas sin fijar** mantiene el archivo activo y todos los fijados. Si cancelas un aviso de guardado, el grupo sigue abierto.

**⇧⌘T** vuelve a abrir desde disco una de las últimas 20 rutas cerradas de la ventana. Los cambios descartados y los documentos que nunca se guardaron quedan fuera del historial. Con **⌥⌘T** puedes agrupar los proyectos como pestañas en el mismo espacio de pantalla. Las tareas de proyectos ocultos siguen en curso. Vuelve a pulsarlo para separar y organizar las ventanas.

## Grafo de código

Abre la carpeta del proyecto, selecciona un archivo y pulsa **⌥⌘G**. El archivo central aparece en rojo, sus consumidores a la izquierda en verde y sus dependencias a la derecha en violeta. La cifra de posibles afectados cuenta los consumidores directos e indirectos, sin repetir archivos ni contar el propio nodo.

- Haz clic en un nombre para centrar el grafo. La línea o la flecha ↗ abre el origen de la relación en el editor. Usa el selector superior para elegir otro archivo, la flecha de regreso para deshacer la navegación y los controles inferiores para paginar.
- **Analizar impacto** añade un borrador a la tarea del agente seleccionado. Incluye rutas, nombres de referencias, líneas y posibles afectados. Puedes editar el borrador, ejecutarlo con confirmación o abrir **Flujo** para usarlo como objetivo si el flujo está vacío.
- Usa **⌘R** para volver a indexar. Se toma el texto del editor en el archivo activo, incluidos cambios sin guardar. Los demás se leen de disco. Si un agente editó el archivo activo, compara y recarga su contenido para que el grafo refleje la versión nueva.
- El análisis local reconoce llamadas en Blood y determinadas importaciones y módulos de JavaScript, TypeScript, Python y Rust. Muestra un ejemplo por par de archivos y dirección. Es una aproximación léxica. Puede omitir usos dinámicos, alias de configuración, declaraciones ambiguas, pruebas y archivos generados. No equivale al análisis de tipos del compilador.
- El recorrido se limita a 160 archivos, 3 MiB de texto y 1 024 relaciones. Se indica **parcial** si se alcanza un límite. Sin un proyecto compatible puedes recorrer hasta 300 declaraciones del documento actual.

## Flujos de agentes

Abre **⌥⌘A**, escribe un objetivo y elige una de las dos plantillas. **Crear flujo** prepara la tarea. A continuación puedes ajustar el agente de cada fase con el selector del nodo. Para elegir modelo o conectar una API usa **Agentes** y **Entorno**.

| Plantilla | Fases | Cuándo se habilita el resultado final |
| --- | --- | --- |
| Plan y edición | Plan → Implementación → Revisión | Al completarse la implementación |
| Doble revisión | Revisión de lógica y revisión de fiabilidad → Síntesis | Cuando terminan las dos revisiones independientes |

Cada fase se inicia desde su propio botón y pide confirmación. El ojo muestra las instrucciones y los resultados que se transferirán. La aplicación añade las instrucciones de permisos y la ruta del documento activo, si corresponde. Para trabajar en paralelo elige dos clientes distintos y ejecuta cada revisión. Un mismo cliente puede hacer ambas por turnos. La síntesis recibe las dos respuestas y cada revisor recibe solo el objetivo y sus propias instrucciones.

Solo **Implementación** solicita permisos de escritura a una CLI. El agente por API admite análisis y síntesis. En los documentos compatibles del proyecto, **Enviar con lectura**, cuando esté disponible, autoriza también a consultar el archivo activo durante esa fase. **Enviar** mantiene la lectura desactivada. Se aplican los mismos límites de solicitudes que en el panel de API.

Cada respuesta anterior se adjunta como texto citado y se limita a unos 16 kB. Tras una edición pueden incluirse hasta 24 nombres de archivos con cambios observados. Los parches no se adjuntan automáticamente. Una respuesta puede contener código o información sensible. Revisa el contexto antes de pasarlo a otro proveedor.

**Detener** cancela la fase elegida. Puedes preparar de nuevo un paso interrumpido. Si repites un paso completado se invalidan únicamente sus resultados dependientes. El flujo, sus respuestas y los borradores se conservan en memoria mientras el proyecto siga abierto. Un flujo terminado significa que los procesos devolvieron resultados. Comprueba los cambios y ejecuta las pruebas de tu proyecto antes de aceptarlos.

## Proyectos en paralelo

Abre dos carpetas sucesivamente con **⇧⌘O** o con el botón **+** de la barra superior. El primer proyecto ocupa la ventana inicial y el segundo se organiza junto al primero. **⌥⌘2** vuelve a distribuir las ventanas y **⌥⌘1** amplía el proyecto activo. Usa la barra superior para cambiar de proyecto y ver qué agente está seleccionado y cuántas tareas tiene en curso.

Cada ventana tiene documentos, deshacer, búsqueda, agentes, borradores, registro de cambios y una conexión API independientes. Puedes abrir hasta 16 ventanas. La cantidad que cabe simultáneamente depende del área disponible en pantalla. Las ventanas estrechas alternan el explorador y el panel de agentes para conservar espacio para el código. El panel **Entorno** pertenece al proyecto visible. **⇧⌘W** cierra solo esa ventana.

Puedes abrir varios proyectos desde Terminal. Cada ruta de carpeta comienza un proyecto. Los archivos que le sigan se abren en la misma ventana.

```sh
build/BloodCode.app/Contents/MacOS/BloodCode /ruta/proyecto-a /ruta/proyecto-b
```

## Selección de agente y plugins

**Entorno** o **⇧⌘I** muestra tecnologías, herramientas, familias de plugins y la CLI recomendada. La recomendación cruza los ejecutables encontrados con señales como `CLAUDE.md`, `.codex`, `AGENTS.md`, `.opencode`, `GEMINI.md` y `.antigravity`. Si no hay una coincidencia, propone la primera CLI disponible. La selección se puede cambiar desde la lista. El botón de actualización vuelve a examinar los metadatos.

Abre **Detalles → Ver plugins** para consultar una muestra de nombres de plugins y habilidades del usuario y del proyecto. Se buscan manifiestos y rutas conocidas, incluidos algunos complementos de VS Code y Cursor. Esto no implica que estén cargados, activos o autorizados. La detección no ejecuta scripts ni interpreta configuración del proyecto. Cada CLI administra sus propios plugins. BloodCode no carga extensiones de terceros dentro del editor.

## API y modelos locales

1. Abre **Entorno**. Elige **Automático por clave** o un perfil explícito. Pega la clave únicamente en **Clave API** e introduce el identificador del modelo. El reconocimiento por prefijo es orientativo. Si el prefijo es ambiguo, elige el proveedor. Comprueba el servidor y el modelo en el diálogo.
2. Para **LM Studio** u **Ollama**, inicia el servidor local y elige el perfil. Revisa el puerto y pulsa **Buscar modelos locales**. Se consulta la ruta `/models` de la URL base en loopback sin enviar clave ni código. Si el servidor requiere autenticación introduce el modelo manualmente. Se puede configurar un modelo sin que el servidor esté conectado.
3. Pulsa **Usar conexión** y confirma. El perfil queda disponible en la fila **API · local** de esta ventana. La conexión se puede sustituir o desconectar. La conexión API es independiente de las CLI. La detección del entorno y la elección del perfil no inician inferencias.
4. Escribe una tarea y pulsa **⌘↩**. Revisa el destinatario antes de enviarla. Con **Adjuntar selección** compartes el fragmento seleccionado. Con **Leer archivo** autorizas al modelo a solicitar líneas o búsquedas literales sobre una copia del archivo activo, incluidos cambios sin guardar. Se permiten hasta tres lecturas de 80 líneas y 8 KiB cada una, en un máximo de cuatro solicitudes al proveedor por tarea. El proveedor debe seguir el protocolo de texto JSON que BloodCode incluye en el mensaje.
5. La ruta directa de API está limitada a lectura. Para aplicar cambios puedes pasar la respuesta con **⇧⌘J** a una CLI de tu elección, revisar el borrador y activar la edición de forma explícita. El agente de API no puede iniciar programas ni usar MCP.

| Perfil | Adaptador | URL base inicial |
| --- | --- | --- |
| MrGreen | Chat Completions o Messages para Lite | Fijada por el [modelo](mrgreen.md) |
| OpenAI | Chat Completions | https://api.openai.com/v1 |
| Anthropic | Messages | https://api.anthropic.com/v1 |
| OpenRouter | Chat Completions | https://openrouter.ai/api/v1 |
| Gemini | Compatible con OpenAI | https://generativelanguage.googleapis.com/v1beta/openai |
| Ollama | Compatible con OpenAI | http://127.0.0.1:11434/v1 |
| LM Studio | Compatible con OpenAI | http://127.0.0.1:1234/v1 |
| Compatible con OpenAI o Anthropic | Según el perfil | URL base indicada por el usuario |

Indica la base sin el sufijo `/chat/completions` o `/messages`. Las direcciones remotas requieren HTTPS. La única excepción al requisito de clave es la ruta de Lite del perfil MrGreen. HTTP solo está disponible en loopback. Las respuestas se procesan como texto JSON completo de hasta 125 000 bytes. El servidor debe admitir el formato elegido. La consulta tiene un tiempo límite de 180 segundos. El modelo podría estar alojado fuera de tu Mac aunque la URL corresponda a un intermediario local.

**Credenciales.** Cada conexión pertenece a su ventana y se olvida al desconectar o cerrar el proyecto. La aplicación no guarda la clave en preferencias, llavero ni archivos del proyecto. Para enviar solicitudes usa `/usr/bin/curl` con configuración privada por entrada estándar, sin leer curlrc y sin redirecciones. La entrada temporal se abre con permisos 0600 y se desvincula del directorio antes de escribir. El secreto no se pasa en los argumentos ni en el entorno del proceso. Se conserva en memoria durante la sesión, sin garantía de borrado físico. En Claude Code con MrGreen, la credencial se solicita por separado para cada tarea de pago y viaja en el entorno del proceso. Las demás CLI siguen usando sus propias credenciales y permisos.

## Agentes y permisos de las CLI

Se admite una tarea por cliente en cada ventana. Las revisiones pueden coincidir. BloodCode permite editar proyectos independientes en paralelo y bloquea una segunda edición si detecta que las rutas de los proyectos se superponen. La barra derecha conserva en memoria el último resultado y el borrador por cliente. Hacer una prueba de versión reemplaza el último resultado de ese cliente. Cambiar de cliente restablece las casillas de contexto y edición.

| Cliente | Revisión solicitada | Edición solicitada | MCP de BloodCode |
| --- | --- | --- | --- |
| Claude Code con MrGreen | Lite solo texto, Code y Reason con lectura | Code y Reason con acceptEdits | Desactivado en esta integración |
| Claude Code habitual | plan con herramientas de lectura | acceptEdits con herramientas de edición | JSON de sesión con configuración MCP estricta |
| OpenCode | agente plan y reglas de permisos | agente build | JSON temporal mediante OPENCODE_CONFIG |
| Antigravity | plan mediante agy | accept-edits mediante agy | Usa la configuración propia de agy |
| Codex | read-only | workspace-write | Parámetros TOML por invocación |

La detección contempla rutas comunes de usuario, Homebrew y el ejecutable de Codex incluido en algunas instalaciones de ChatGPT. El adaptador de OpenCode selecciona el formato V1 para la ruta `~/.opencode/bin/opencode` y V2 en las demás. Comprueba tu versión si usas una ruta personalizada. La integración con agy es experimental. Los argumentos disponibles cambian entre versiones.

- El cliente se inicia en la carpeta del proyecto mediante NSTask con argumentos independientes. BloodCode no interpreta el prompt en una shell. Las herramientas del cliente sí pueden ejecutar programas según sus propios permisos. El botón Detener solicita terminar el proceso principal. Los procesos secundarios pueden sobrevivir.
- El contexto inicial incluye la tarea y, si procede, la ruta relativa del archivo en foco. **Adjuntar selección** añade el texto seleccionado, hasta 32 000 unidades UTF-16. La CLI puede leer otros archivos del proyecto. Las instrucciones, la selección y algunos parámetros de MCP viajan como argumentos del proceso y podrían ser visibles a otros procesos locales.
- La revisión solicita restricciones a la CLI. El aislamiento efectivo depende de cada cliente, sus permisos, configuración, plugins y servidores externos. Una tarea puede enviar contenido a terceros y generar cargos. No pegues claves en el modelo, la tarea o el registro MCP.
- Cada ejecución es independiente y no interactiva. Los clientes pueden requerir iniciar sesión desde Terminal. El panel muestra procesos lanzados aquí, sin importar las conversaciones de otras ventanas. BloodCode no incluye el mercado de extensiones de VS Code ni un depurador.

## Administrar MCP

Abre **⇧⌘M**. Pulsa **Nuevo**, introduce el nombre y el ejecutable local absoluto con un argumento por línea, o una URL HTTPS sin parámetros, credenciales ni fragmentos. Se admite HTTP solo en localhost o loopback. Para ejecutables locales, no escribas comillas de shell alrededor de las rutas. Marca la casilla para habilitar el servidor y guarda. Para desactivar un servidor, selecciónalo, desmarca la casilla y guarda de nuevo.

El registro se comparte entre ventanas. Al guardar, la app comprueba si otra ventana modificó los datos. El registro reside en `~/Library/Application Support/BloodCode/servers.json`, con permisos 0600 al crearlo. Admite hasta 128 entradas y 64 KiB. Solo los servidores habilitados se pasan a las tareas de edición compatibles, con prefijo `bc_`. Una entrada activa significa que está incluida en la configuración, sin garantía de conectividad. La CLI administra la conexión y sus credenciales. BloodCode no edita los archivos de ajustes de los clientes. Los JSON temporales de ejecución se eliminan al finalizar normalmente. Un cierre abrupto podría dejar un archivo `run-*.json` en esa carpeta.

## Teclado

| Operación | Atajo |
| --- | --- |
| Código, grafo, flujo | ⌥⌘E · ⌥⌘G · ⌥⌘A |
| Volver al código desde un diagrama | Esc o ⌘W |
| Crear flujo desde el campo de objetivo | ⌘↩ |
| Agrupar o separar proyectos | ⌥⌘T |
| Nueva pestaña y reabrir desde disco | ⌘T · ⇧⌘T |
| Fijar o soltar pestaña | ⌥⌘P |
| Mover la pestaña a izquierda o derecha | ⌥⌘[ · ⌥⌘] |
| Cambiar de pestaña | ⌃Tab · ⇧⌃Tab · ⌘1 a ⌘9 |
| Entorno y conexión de IA | ⇧⌘I |
| Nueva ventana, cerrar proyecto | ⇧⌘N · ⇧⌘W |
| Organizar en paralelo, ampliar actual | ⌥⌘2 · ⌥⌘1 |
| Abrir proyecto, archivo o archivo rápido | ⇧⌘O · ⌘O · ⌘P |
| Nuevo, guardar, guardar como, cerrar pestaña | ⌘N · ⌘S · ⇧⌘S · ⌘W |
| Buscar y reemplazar, siguiente, anterior | ⌘F · ⌘G · ⇧⌘G |
| Buscar en proyecto | ⇧⌘F y luego Intro |
| Símbolos, ir a línea, comandos | ⌥⌘O · ⌃G · ⇧⌘P |
| Actualizar el árbol, ocultar explorador | ⌘R · ⌘B |
| Escribir tarea, mostrar u ocultar agentes | ⌘L · ⇧⌘L |
| Revisión de seguridad del borrador (desarrollo) | ⇧⌘U |
| Ejecutar, solicitar detención, pasar respuesta | ⌘↩ · ⌘. · ⇧⌘J |
| MCP, cambios de tarea, comparar, recargar | ⇧⌘M · ⇧⌘K · ⇧⌘D · ⇧⌘R |

## Límites de esta versión

- Texto UTF-8 de hasta 8 MiB por archivo, con BOM opcional y LF o CRLF uniformes. El guardado comprueba cambios externos y utiliza reemplazo atómico. El resaltado se limita a 512 KiB y 5 000 tokens. Se omite la numeración en documentos de más de 50 000 líneas.
- Índice limitado a 50 000 archivos, 4 096 carpetas y 32 niveles. Omite ocultos, enlaces y varios directorios generados. La búsqueda de contenido procesa hasta 1 000 archivos y 12 MiB, con un máximo de 120 líneas de resultados.
- La lista de cambios compara el estado antes y después de una tarea de edición. Puede incluir cambios de otros programas. Examina hasta 3 000 rutas indexadas. Para archivos de texto compatibles guarda hasta 96 KiB por archivo y 5 MiB por captura en memoria. Para otros archivos compara tamaño y fecha. Las diferencias son vistas previas abreviadas de hasta 64 KiB cada una, con 1 MiB total de vistas. La lista se reinicia al cambiar de proyecto o cerrar la aplicación.
- Desde la versión 0.6.1, la salida de la CLI se muestra al terminar el proceso y tras la revisión local. Si la captura supera 128 KiB, BloodCode descarta la salida truncada. Si detecta contenido de riesgo en una respuesta, la oculta e impide pasarla a otro agente o fase. Solicita un resultado más breve y sin datos sensibles. La captura temporal, desvinculada de su nombre en disco, puede crecer hasta que termina el proceso.

## Compilar y probar

Requiere macOS sobre Apple Silicon, herramientas de línea de comandos de Xcode y Blood 0.0.28 en PATH. El script de shell solo coordina la compilación, la copia de recursos y la firma ad hoc. No requiere descargar paquetes del proyecto.

```sh
blood version
blood check
blood lint
blood test --release --engine native --guard
./build.sh
open build/BloodCode.app
```

También puedes indicar el ejecutable con `BLOOD=/ruta/al/compilador/blood ./build.sh`. Para abrir un proyecto como argumento, usa `build/BloodCode.app/Contents/MacOS/BloodCode /ruta/al/proyecto`. Para regenerar el icono opcionalmente, ejecuta `(cd icon && blood run icon.main && cp BloodCode.icns ../resources/)` antes de compilar.

Las pruebas de integración usan procesos locales y archivos temporales. En una copia aislada de la aplicación se probó la navegación entre archivos y proyectos, el salto desde una relación a su línea de código, el borrador de impacto y una doble revisión completa con respuestas simuladas de un proceso local. No se usaron claves reales ni se verificaron inferencias en vivo, autenticación, MCP remoto o ejecución de agy.
