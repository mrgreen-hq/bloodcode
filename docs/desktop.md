# BloodCode para Windows y Linux

Esta edición preliminar para equipos **x64** incluye Java 21. Puedes editar archivos sin conexión. Las consultas a MrGreen requieren internet y las herramientas de línea de comandos (CLI) se instalan por separado.

## Abrir la aplicación

Elige el archivo de tu sistema en [Releases](https://github.com/mrgreen-hq/bloodcode/releases). Compara su SHA-256 con el publicado antes de extraerlo. Los ejemplos usan la versión 0.6.0 y una carpeta de descarga sin instalaciones previas.

### Windows

En PowerShell, desde la carpeta de descarga, comprueba la suma con `Get-FileHash .\BloodCode-0.6.0-windows-x64.zip -Algorithm SHA256`. Usa **Extraer todo** y abre **BloodCode.exe** dentro de la carpeta **BloodCode**. Conserva junto al lanzador el archivo JAR y las carpetas de bibliotecas y de Java.

### Linux

Usa una sesión de escritorio. Desde la carpeta de descarga, comprueba la suma con `sha256sum BloodCode-0.6.0-linux-x64.tar.gz`. Extrae el paquete conservando los permisos y abre el lanzador.

```sh
tar -xzf BloodCode-0.6.0-linux-x64.tar.gz
./BloodCode/bloodcode
```

Ambos lanzadores aceptan como primer argumento la ruta de un proyecto. Para actualizar, extrae la nueva versión en otra carpeta y vuelve a abrir tus proyectos.

## Revisar un fragmento

1. Pulsa **Abrir carpeta de confianza**. Con **Ctrl+P** busca un archivo por nombre o ruta y ábrelo con **Intro**.
2. Selecciona una función en el editor. En **Agentes**, elige **MrGreen · API directa** y un modelo. Activa **Adjuntar selección** para incluir el fragmento y la ruta relativa del archivo. La selección puede contener cambios sin guardar.
3. Pulsa **Pruebas** o escribe «Propón tres casos límite y explica qué resultado esperarías». Los botones de sugerencias solo añaden texto al borrador.
4. Pulsa **Ctrl+Intro** o **Revisar y enviar**. Comprueba el destinatario y el texto. Si el modelo es de pago, introduce la clave de MrGreen en el campo protegido de la confirmación. La consulta puede generar cargos. Acepta para enviarla.

**Lite está pendiente de activación en el servidor.** La integración usa `https://chat.mrgreen.sh/api/bloodcode/v1/messages`. Si la ruta aún no responde o se agota la cuota, puedes abrir [Chat web](https://chat.mrgreen.sh/) con **Ctrl+Mayús+I**. El botón abre el navegador sin transferir el borrador. BloodCode nunca reintenta la tarea con un modelo de pago.

## Elegir modelo y permisos

| Modelo de MrGreen | API directa | Claude Code | Clave de MrGreen |
| --- | --- | --- | --- |
| `mrgreen/lite` | Solo texto | Solo texto, sin herramientas | Sin clave personal |
| `mrgreen/code`, `mrgreen/reason` | Solo texto | Consulta o edición | Por tarea |
| `mrgreen/fast`, `mrgreen/pro`, `mrgreen/judge`, `mrgreen/capable`, `mrgreen/economy` | Solo texto | Usa la API directa | Por tarea |

La **API directa** solo comparte el texto que revisas. Para los siete modelos de pago usa `https://api.mrgreen.sh/v1/chat/completions`. No ejecuta herramientas ni necesita una CLI. BloodCode mantiene la clave en memoria durante la tarea, sin guardarla en el proyecto ni en las preferencias.

Para **Claude Code**, selecciona **Elegir ejecutable** y busca una instalación de confianza. Con Code y Reason, Claude recibe la clave en el entorno del proceso y usa `https://api.mrgreen.sh/v1/messages`. En Lite recibe un marcador público sin privilegios. El adaptador de MrGreen usa el modo mínimo de Claude, excluye los servidores MCP y evita heredar credenciales del proceso principal.

**Otras cuentas.** Puedes dejar el modelo vacío en Claude Code, Codex, OpenCode o Antigravity para usar su modelo predeterminado, o escribir un identificador de la CLI. Estas tareas emplean la autenticación de la herramienta. En Windows selecciona el binario `.exe`. Los lanzadores `.cmd` y `.bat` quedan excluidos. En Linux elige un archivo ejecutable sin permiso de escritura para otros usuarios.

| Herramienta | Consulta solicitada | Con **Permitir edición** |
| --- | --- | --- |
| Claude Code | Plan con lectura, búsqueda y listado para modelos distintos de Lite | Añade edición y escritura |
| Codex | `read-only` con `--ignore-user-config` | `workspace-write` |
| OpenCode 2 | Agente `plan` en un servidor privado con `--standalone` | Agente `build` |
| Antigravity | `plan` con `--sandbox` | `accept-edits` |

Usa versiones compatibles con estas opciones. Cada CLI se ejecuta con tus permisos y puede consultar archivos del proyecto, cargar su configuración o transmitir datos. Los modos de consulta dependen de cada herramienta. El texto de la tarea viaja en los argumentos del proceso y la clave de Claude con MrGreen viaja en su entorno. Otros procesos con permisos suficientes podrían verlos. Evita incluir secretos en el borrador, el modelo o la selección.

## Guardar y recuperar cambios

Para crear archivos y guardar copias utiliza una carpeta que admita enlaces físicos, como NTFS o ext4. El guardado de cambios requiere reemplazo atómico. Guarda las pestañas pendientes con **Ctrl+S** antes de permitir edición. Usa un proyecto con respaldo y evita ejecutar dos agentes sobre los mismos archivos desde ventanas distintas. Cada ventana admite una tarea a la vez.

Al terminar una CLI, BloodCode revisa los archivos abiertos y marca con `!` los que cambiaron en disco. Revisa los cambios en tu sistema de control de versiones. **Ctrl+Mayús+S** guarda una copia con un nombre nuevo y **Ctrl+Mayús+R** recarga el contenido del disco. **Detener** interrumpe la tarea local. Las escrituras ya realizadas y los datos ya enviados no se revierten.

| Acción | Atajo |
| --- | --- |
| Abrir otro proyecto | **Ctrl+Mayús+O** |
| Crear un archivo en una carpeta existente | **Ctrl+N** |
| Buscar y reemplazar en el documento | **Ctrl+F** |
| Buscar la siguiente coincidencia | **F3** |
| Ir a línea | **Ctrl+G** |
| Enfocar la tarea | **Ctrl+L** |
| Detener la tarea | **Ctrl+Mayús+.** |
| Cerrar pestaña o proyecto | **Ctrl+W** o **Ctrl+Mayús+W** |

## Límites de esta edición

- El editor admite texto UTF-8 de hasta 8 MiB con saltos de línea uniformes LF o CRLF. El explorador omite archivos ocultos, enlaces y algunas carpetas generadas. Si indica **índice parcial**, abre una subcarpeta para acotar la búsqueda.
- Lite admite una pregunta de hasta 10 000 unidades UTF-16, incluido el contexto, y solicita hasta 2 048 tokens de respuesta. Cada tarea admite hasta 96 kB de texto. En Windows las CLI tienen un límite adicional de 15 000 unidades UTF-16.
- La API espera hasta tres minutos y admite respuestas de hasta 125 000 bytes. Las CLI disponen de cinco minutos y su salida se limita a 128 KiB. Si se supera un límite, reduce la selección o divide la consulta.
- El grafo de código, los flujos de varias fases y la configuración de servidores MCP del editor siguen siendo funciones de la [edición de macOS](macos.md).
