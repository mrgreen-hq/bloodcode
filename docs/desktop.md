# BloodCode para Windows y Linux

Desde **0.7.0**, la edición **x64** usa un ejecutable compilado con Blood y una interfaz Tcl/Tk. Puedes explorar proyectos, editar archivos y preparar borradores de MrGreen Cyber sin conexión. Las consultas a MrGreen necesitan internet. Las herramientas de línea de comandos (CLI) se instalan por separado.

## Abrir la aplicación

Busca el archivo de tu sistema en [Releases](https://github.com/mrgreen-hq/bloodcode/releases). Los ejemplos usan los nombres de los paquetes de 0.7.0. Antes de extraerlos, compara la suma SHA-256 con la publicada para esa versión. Si actualizas desde 0.6.1, extrae todo en una carpeta nueva. Vuelve a abrir tus proyectos y actualiza cualquier [configuración MCP](security-harness.md#conectar-un-cliente-de-agentes-por-mcp) que apunte al JAR anterior.

### Windows

Necesitas el redistribuible de Microsoft Visual C++ 2015–2022 para **x64**. El ZIP incluye Tcl/Tk. Desde la carpeta de descarga, en PowerShell, comprueba la suma.

```powershell
Get-FileHash .\BloodCode-0.7.0-windows-x64.zip -Algorithm SHA256
```

Usa **Extraer todo** y abre **BloodCode.exe** dentro de **BloodCode**. Conserva las DLL y la carpeta `lib` junto al ejecutable. Para acceder a la API directa, BloodCode usa `curl.exe` de `System32`.

### Linux

Abre una sesión gráfica con X11 o XWayland. En Debian o Ubuntu instala las bibliotecas de Tk, las fuentes, el lanzador del navegador y curl.

```sh
sudo apt install libtk8.6 fonts-dejavu-core xdg-utils curl
```

En la carpeta de descarga, ejecuta `sha256sum BloodCode-0.7.0-linux-x64.tar.gz`. Cuando hayas verificado la suma, extrae el paquete conservando los permisos y abre el editor.

```sh
tar -xzf BloodCode-0.7.0-linux-x64.tar.gz
./BloodCode/bloodcode
```

En ambos sistemas puedes pasar una carpeta de proyecto como primer argumento. Para comprobar la versión desde una terminal usa `--version`.

## Orientarse en la ventana

En la [interfaz en desarrollo](../README.md#windows), la ruta bajo las pestañas identifica el documento incluso con el explorador oculto. **Nuevo** indica que aún no se ha creado en disco. **Sin guardar** marca las ediciones pendientes. **Cambio externo** tiene prioridad si la copia del disco cambió. En ese caso compara las dos versiones antes de recargar.

Con **Ctrl+F**, **Intro** en el campo de búsqueda avanza y **Mayús+Intro** retrocede. Al estrechar el editor, los botones pasan debajo de los campos. **Esc** devuelve el foco al documento. Pulsa la posición de la barra inferior para saltar a una línea.

Selecciona varias líneas y pulsa **Ctrl+L**. Si activas **Adjuntar selección**, el indicador junto al botón de envío muestra cuántas líneas has elegido o te pide seleccionar texto. El [ejemplo de Linux](../README.md#linux) muestra cómo revisar el contenido antes de enviar.

## Revisar un fragmento

1. Abre una carpeta de confianza. Con **Ctrl+P** busca un archivo por nombre o ruta y ábrelo con **Intro**.
2. Selecciona una función en el editor. En **Agentes**, elige **MrGreen · API directa** y un modelo. Activa **Adjuntar selección** para incluir el fragmento y la ruta relativa del archivo. La selección puede contener cambios sin guardar.
3. Pulsa **Pruebas** o escribe «Propón tres casos límite y explica qué resultado esperarías». Los botones de sugerencias solo añaden texto al borrador.
4. Desde **Tarea**, pulsa **Ctrl+Intro** o **Revisar y enviar**. Comprueba el destinatario y el mensaje antes de confirmar. Si el modelo es de pago, se abrirá un segundo diálogo para la clave de MrGreen. La consulta puede generar cargos.

**Lite está pendiente de activación en el servidor.** La integración usa `https://chat.mrgreen.sh/api/bloodcode/v1/messages`. Si la ruta aún no responde o se agota la cuota, puedes abrir [Chat web](https://chat.mrgreen.sh/) con **Ctrl+Mayús+I**. El botón abre el navegador sin transferir el borrador. BloodCode nunca reintenta la tarea con un modelo de pago.

## MrGreen Cyber

En **Agentes → MrGreen Cyber** (**Ctrl+Alt+U**) prepara un triaje, una cronología o un plan de remediación. Para obtener recuentos locales, selecciona primero una exportación JSON de Wazuh, Elastic Security o Microsoft Sentinel y activa **Resumir las alertas JSON seleccionadas en el editor**. Pulsa **Vista previa** y después **Usar borrador**. El envío requiere otra confirmación. **Salir de Cyber** conserva el texto y permite elegir de nuevo los permisos.

El [manual de MrGreen Cyber](security-harness.md) incluye un caso ficticio, los formatos aceptados, la conexión de clientes por MCP y las habilidades que acompañan a la aplicación.

## Revisar una tarea antes de compartirla

1. Prepara el borrador y selecciona el modelo. Pulsa **Revisión local** junto a **Respuesta**. La revisión se ejecuta en tu equipo sin llamar al proveedor ni iniciar el ejecutable.
2. Comprueba el destino, el tipo de acceso, los permisos de edición y si se adjuntará la selección con su ruta relativa. Si aparece un bloqueo, corrige la tarea o desactiva **Adjuntar selección** y vuelve a revisar.
3. Puedes añadir una indicación para que el agente justifique los hallazgos. Esta acción conserva la tarea y desactiva los adjuntos y la edición. Si vuelves a necesitar la selección, marca la casilla antes de enviar.
4. Pulsa **Ctrl+Intro** para ver el mensaje completo. Revisa el texto y, si usas una CLI, el ejecutable y la carpeta. Confirma solo si quieres enviar la tarea.

BloodCode repite los [controles locales](../SECURITY.md) al enviar y oculta las respuestas en las que detecta posibles credenciales o caracteres de control. Una CLI puede leer archivos por su cuenta incluso si desactivas **Adjuntar selección**. Para limitar el contexto a tu mensaje y al fragmento elegido, utiliza la API directa.

## Elegir modelo y permisos

| Modelo de MrGreen | API directa | Claude Code | Clave de MrGreen |
| --- | --- | --- | --- |
| `mrgreen/lite` | Solo texto | Solo texto, sin herramientas | Sin clave personal |
| `mrgreen/code`, `mrgreen/reason` | Solo texto | Consulta o edición | Por tarea |
| `mrgreen/fast`, `mrgreen/pro`, `mrgreen/judge`, `mrgreen/capable`, `mrgreen/economy` | Solo texto | Usa la API directa | Por tarea |

La **API directa** solo comparte el texto que revisas. Para los siete modelos de pago usa `https://api.mrgreen.sh/v1/chat/completions`. No ejecuta herramientas ni necesita una CLI. BloodCode mantiene la clave en memoria durante la tarea, sin guardarla en el proyecto ni en las preferencias.

Al cambiar de proveedor, el editor desactiva **Adjuntar selección** y **Permitir edición**. Recuerda el ejecutable elegido para cada CLI durante la sesión.

Para **Claude Code**, selecciona **Elegir ejecutable** y busca una instalación de confianza. Con Code y Reason, Claude recibe la clave en el entorno del proceso y usa `https://api.mrgreen.sh/v1/messages`. En Lite recibe un marcador público sin privilegios. El adaptador de MrGreen usa el modo mínimo de Claude, excluye los servidores MCP y evita heredar credenciales del proceso principal.

**Otras cuentas.** Inicia sesión en la herramienta antes de usarla en el editor. Puedes dejar el modelo vacío en Claude Code, Codex, OpenCode o Antigravity para usar su modelo predeterminado, o escribir un identificador de la CLI. BloodCode crea un entorno limitado para cada proceso. Las CLI pueden usar su perfil local y no reciben las claves API, tokens ni ajustes de proxy de la terminal.

En Windows selecciona un binario `.exe` y una carpeta de proyecto en una unidad con letra. Los lanzadores `.cmd` y `.bat`, las rutas UNC y los nombres de dispositivo quedan excluidos. En Linux elige un archivo ejecutable sin permiso de escritura para otros usuarios.

| Herramienta | Consulta solicitada | Con **Permitir edición** |
| --- | --- | --- |
| Claude Code | Plan con lectura, búsqueda y listado para modelos distintos de Lite | Añade edición y escritura |
| Codex | `read-only` con `--ignore-user-config` | `workspace-write` |
| OpenCode 2 | Agente `plan` en un servidor privado con `--standalone` | Agente `build` |
| Antigravity | `plan` con `--sandbox` | `accept-edits` |

Usa versiones compatibles con estas opciones. Cada CLI se ejecuta con tus permisos y puede consultar archivos del proyecto, cargar su configuración o transmitir datos. Los modos de consulta dependen de cada herramienta. El texto de la tarea viaja en los argumentos del proceso y la clave de Claude con MrGreen viaja en su entorno. Otros procesos con permisos suficientes podrían verlos. Evita incluir secretos en el borrador, el modelo o la selección.

## Guardar y recuperar cambios

Para crear archivos y guardar copias utiliza una carpeta que admita enlaces físicos, como NTFS o ext4. El guardado de cambios requiere reemplazo atómico. Guarda las pestañas pendientes con **Ctrl+S** antes de permitir edición. Usa un proyecto con respaldo y evita ejecutar dos agentes sobre los mismos archivos desde ventanas distintas. Cada ventana admite una tarea a la vez.

Al terminar una CLI, BloodCode revisa los archivos abiertos y marca con `!` los que cambiaron en disco. Revisa los cambios en tu sistema de control de versiones. **Ctrl+Mayús+S** guarda una copia con un nombre nuevo y **Archivo → Recargar desde disco** recupera el contenido del disco. **Detener** interrumpe la tarea local. Las escrituras ya realizadas y los datos ya enviados no se revierten.

| Acción | Atajo |
| --- | --- |
| Abrir otro proyecto | **Ctrl+Mayús+O** |
| Actualizar el índice y comprobar cambios | **F5** |
| Mostrar u ocultar el explorador | **Ctrl+B** |
| Mostrar u ocultar el panel de agentes | **Ctrl+J** |
| Crear un archivo en una carpeta existente | **Ctrl+N** |
| Buscar y reemplazar en el documento | **Ctrl+F** |
| Buscar la siguiente coincidencia | **F3** |
| Buscar la anterior en la interfaz en desarrollo | **Mayús+F3** |
| Ir a línea | **Ctrl+G** |
| Enfocar la tarea | **Ctrl+L** |
| Revisión local del borrador | **Ctrl+Mayús+U** |
| Detener la tarea | **Ctrl+Mayús+.** |
| Cerrar la pestaña o salir de BloodCode | **Ctrl+W** o **Ctrl+Mayús+W** |

## Límites de esta edición

- El editor admite texto UTF-8 de hasta 8 MiB con saltos de línea uniformes LF o CRLF. El explorador indexa los nombres de hasta 50 000 archivos y muestra hasta 300 coincidencias por búsqueda. Omite archivos ocultos, enlaces y algunas carpetas generadas. Si indica **Parcial**, abre una subcarpeta para acotar la búsqueda.
- Lite admite una pregunta de hasta 10 000 unidades UTF-16, incluido el contexto, y solicita hasta 2 048 tokens de respuesta. Cada tarea admite hasta 96 kB de texto. En Windows las CLI tienen un límite adicional de 15 000 unidades UTF-16.
- La API espera hasta tres minutos y admite respuestas de hasta 125 000 bytes. Las CLI disponen de cinco minutos y su salida se limita a 128 KiB. Si se supera un límite, reduce la selección o divide la consulta.
- El grafo de código, los flujos de varias fases y la gestión de servidores MCP externos siguen siendo funciones de la [edición de macOS](macos.md).
