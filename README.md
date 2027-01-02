<p align="center">
  <img src="docs/assets/banner.svg" alt="BloodCode de MrGreen. Editor para macOS, Windows y Linux" width="100%">
</p>

<p align="center">
  <a href="https://github.com/mrgreen-hq/bloodcode/actions/workflows/ci.yml"><img alt="Pruebas de BloodCode" src="https://github.com/mrgreen-hq/bloodcode/actions/workflows/ci.yml/badge.svg?event=pull_request"></a>
  <a href="https://github.com/mrgreen-hq/bloodcode/releases/tag/v0.7.0"><img alt="Versión preliminar 0.7.0" src="https://img.shields.io/badge/preliminar-v0.7.0-ff758b?labelColor=282d3d"></a>
  <a href="LICENSE"><img alt="Licencia de uso personal" src="https://img.shields.io/badge/licencia-uso_personal-7edac2?labelColor=282d3d"></a>
</p>
<p align="center">
  <a href="#recorrido-visual"><strong>Recorrido visual</strong></a> ·
  <a href="#windows">Windows</a> ·
  <a href="#macos">macOS</a> ·
  <a href="#linux">Linux</a> ·
  <a href="#atajos">Atajos</a>
</p>

**BloodCode es un editor de código con agentes de IA opcionales.** Trabaja sin conexión, selecciona una función y pide a un agente que la explique, revise o proponga pruebas. Antes de enviar la tarea puedes revisar el texto, el destino y los permisos.

[Descargar](#descargas) · [MrGreen Cyber](#mrgreen-cyber) · [Primeros pasos](#prueba-con-una-función) · [Modelos](#modelos-de-mrgreen) · [Cambios](CHANGELOG.md) · [Contribuir](CONTRIBUTING.md) · [Seguridad](SECURITY.md)

## Descargas
<p>
  Instalación y verificación en
  <a href="docs/desktop.md#windows">Windows</a> ·
  <a href="docs/macos.md#verificar-la-descarga">macOS</a> ·
  <a href="docs/desktop.md#linux">Linux</a>
</p>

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

## Recorrido visual

**¿Qué pasa si el umbral de prioridad media sube de 4 a 5?** Abre la carpeta [Centinela](docs/examples/centinela/README.md) del repositorio y busca [`src/alertas.py`](docs/examples/centinela/src/alertas.py). En el código de partida, los niveles 4, 8 y 12 marcan el comienzo de cada categoría. Puedes seguir los tres recorridos con datos ficticios, sin instalar agentes ni enviar consultas.

> **Interfaz en desarrollo.** Para probar los controles nuevos, [compila esta revisión](CONTRIBUTING.md#compilar-y-probar). Las [descargas de 0.7.0](#descargas) conservan el diseño anterior.

### Windows

Abre `src/alertas.py` con **Ctrl+P**. Pulsa **Ctrl+G**, escribe `14` y pulsa **Intro**. Cambia `>= 4` por `>= 5`. Aparece un punto en la pestaña y **Sin guardar** junto a la ruta. Con **Ctrl+F**, busca `prioridad`. Usa **F3** para avanzar hasta la llamada en `resumir`. **Mayús+F3** vuelve a la coincidencia anterior.

![Vista de Windows con el umbral editado, la búsqueda de prioridad en la línea 20 y el aviso Sin guardar.](docs/assets/experience/windows.png)

*Vista Tcl/Tk para Windows ejecutada bajo Wine con fuentes de sustitución.* El campo **Sustituir** contiene `clasificar` para ilustrar la búsqueda. Escribir ahí conserva los nombres del código hasta pulsar **Reemplazar**.

<details>
<summary><strong>Comprobar el caso límite y deshacer el cambio</strong></summary>

Con el nuevo umbral, el nivel 4 pasa de **Media** a **Baja**. Los dos eventos del ejemplo tienen niveles 5 y 12, así que su informe sigue igual. La prueba de límites sí detecta la diferencia.

1. En una copia del ejemplo, guarda con **Ctrl+S**. Desde una terminal en `centinela`, ejecuta `py -3 -B -m unittest discover -s tests -v` o `python3 -B -m unittest discover -s tests -v`. Necesitas Python 3.9 o posterior.
2. Busca `nivel=4` en el fallo de [`test_limites`](docs/examples/centinela/tests/test_prioridad.py). Restablece `>= 4`, guarda y repite el comando. Deben pasar las tres pruebas.

Si solo querías ver el indicador, cierra la búsqueda con **Esc** y deshaz la edición sin guardar con **Ctrl+Z**.

</details>

### macOS

Abre `src/alertas.py` con **⌘P**. Pulsa **⌃G**, escribe `19` y pulsa **Intro** para saltar a `resumir`. El número resaltado en el margen coincide con la posición del pie. Selecciona varias líneas para ver cuántas abarca el fragmento. La captura muestra Codex detectado y una tarea sin ejecutar.

![BloodCode en macOS con tres pestañas, el archivo alertas.py en primer plano, la línea 19 activa y Codex seleccionado.](docs/assets/experience/macos.png)

<details>
<summary><strong>Encontrar un comando y saltar a un símbolo</strong></summary>

Pulsa **⇧⌘P**. Usa las flechas para recorrer los comandos o escribe `símbolo` y pulsa **Intro**. Busca `urgentes`. El resultado permite saltar a la declaración en el archivo actual. La próxima vez usa directamente **⌥⌘O**.

![Lista de comandos en AppKit con Ir a símbolo resaltado y los atajos alineados a la derecha.](docs/assets/experience/comandos.png)

</details>

<details>
<summary><strong>Seguir una importación y averiguar qué archivos podrían verse afectados</strong></summary>

Con `alertas.py` activo, pulsa **⌥⌘G**. A la izquierda, `informe.py` usa el módulo. A la derecha, `modelo.py` define `Alerta`. El recuento incluye a `main.py` como consumidor indirecto a través de `informe.py`.

![Grafo local con informe.py a la izquierda, alertas.py en el centro y modelo.py a la derecha.](docs/assets/experience/grafo.png)

Pulsa el nombre de un archivo para centrarlo o **↗** para ir a la referencia. **Analizar impacto** prepara un borrador. El [grafo](docs/macos.md#grafo-de-código) reconoce patrones de importación y puede omitir referencias dinámicas.

</details>

<details>
<summary><strong>Preparar dos revisiones independientes sin arrancar los agentes</strong></summary>

Abre **Flujo** con **⌥⌘A**. Escribe «Revisa los límites de prioridad. Propón pruebas para cada transición y comprueba el informe de ejemplo». Elige **Doble revisión** y pulsa **Crear flujo**.

![Dos revisiones listas para ejecutarse en macOS. La síntesis espera los dos resultados y el contador está en cero.](docs/assets/experience/flujo.png)

Puedes inspeccionar las instrucciones con el icono del ojo y elegir un cliente disponible en cada fase. El contador empieza en **0 de 3**. Cada ejecución requiere confirmación y **Síntesis** espera ambas respuestas. Para trabajar con permisos de escritura, consulta [Plan y edición](docs/macos.md#flujos-de-agentes).

</details>

### Linux

En `src/alertas.py`, selecciona la función `prioridad` desde `def` hasta `return "Baja"`. Pulsa **Ctrl+L** para escribir una tarea. Elige **MrGreen · API directa** y `mrgreen/reason`, activa **Adjuntar selección** y comprueba que el panel indique **11 líneas**.

![BloodCode en Linux con las líneas 6 a 16 seleccionadas y una consulta sobre tres niveles escrita en el panel de agentes.](docs/assets/experience/linux.png)

<details>
<summary><strong>Comprobar qué texto saldría del equipo y cancelar</strong></summary>

Escribe «Propón tres pruebas para prioridad. Incluye los niveles 3, 4 y 12 con el resultado esperado». Con el umbral original, los resultados son **Baja**, **Media** y **Crítica**.

1. Pulsa **Revisión local** para comprobar el destino y los permisos. Cierra la revisión sin añadir instrucciones.
2. Pulsa **Revisar y enviar** para leer el mensaje. Verás el modelo, la advertencia de consumo, la ruta relativa y el fragmento.
3. Pulsa **Cancelar** para conservar la tarea. Desactiva **Adjuntar selección** y abre el diálogo de nuevo. Desaparecen la ruta y el código adjuntos.

![Diálogo Revisar envío de Linux con destinatario, modalidad de consulta, selección y botones Cancelar y Enviar tarea.](docs/assets/experience/revision.png)

Una CLI puede leer archivos con tus permisos. Antes de autorizar cambios, guarda el trabajo y prepara una copia o un repositorio con historial. [Consulta los límites de cada cliente](docs/desktop.md#elegir-modelo-y-permisos).

</details>

<details>
<summary><strong>Ganar espacio y resolver un cambio externo en Linux o Windows</strong></summary>

Oculta **Agentes** con **Ctrl+J** y arrastra el separador del explorador. La ruta del documento sigue a la vista. Haz clic en **Ln** en el pie para ir a otra línea.

En una copia de prueba, modifica el archivo desde otra ventana, guarda allí y pulsa **F5** en BloodCode. El signo **!** y la etiqueta **Cambio externo** indican que el contenido del disco ha cambiado.

![Ventana de Linux con el panel de agentes oculto, búsqueda abierta y aviso de cambio externo para alertas.py.](docs/assets/experience/compacta.png)

Si también editaste el archivo en BloodCode, usa **Ctrl+Mayús+S** para guardar una copia antes de descartar cambios. Comprueba ambas versiones y usa **Archivo → Recargar desde disco** en el documento original cuando quieras recuperar el contenido del disco.

</details>

<details>
<summary><strong>Repetir un triaje con los dos eventos de Centinela</strong></summary>

1. Abre [`datos/eventos.json`](docs/examples/centinela/datos/eventos.json) y selecciona el contenido completo. En **Agentes → MrGreen Cyber**, elige **Triaje**, **Wazuh** y la referencia opcional `INC-42`.
2. Activa el resumen del JSON seleccionado y pulsa **Vista previa**. El análisis local cuenta una alerta crítica y una media. Las descripciones quedan fuera del borrador.
3. Pulsa **Usar borrador** para llevar la tarea al panel sin adjuntos ni edición. También puedes cancelar. El envío al agente requiere una confirmación aparte.

![Vista previa de Cyber en Linux para INC-42 con dos alertas de Wazuh y el resumen por gravedad.](docs/assets/experience/cyber.png)

</details>

## Atajos

| Acción | Windows y Linux | macOS |
| --- | --- | --- |
| Abrir carpeta | Ctrl+Mayús+O | ⇧⌘O |
| Buscar archivo | Ctrl+P | ⌘P |
| Buscar y reemplazar | Ctrl+F | ⌘F |
| Siguiente coincidencia | F3 | ⌘G |
| Coincidencia anterior | Mayús+F3 | ⇧⌘G |
| Ir a línea | Ctrl+G | ⌃G |
| Mostrar u ocultar el explorador | Ctrl+B | ⌘B |
| Mostrar u ocultar agentes | Ctrl+J | ⇧⌘L |
| Escribir una tarea | Ctrl+L | ⌘L |
| Revisar permisos | Ctrl+Mayús+U | ⇧⌘U |
| Revisar el envío desde la tarea | Ctrl+Intro | ⌘↩ |
| Abrir MrGreen Cyber | Ctrl+Alt+U | ⌥⌘U |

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
