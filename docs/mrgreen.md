# MrGreen en BloodCode

Las tres ediciones comparten el catálogo de modelos, los destinos de red y la política de acceso de Lite. El momento en que se solicita la clave depende de la plataforma.

## Elegir un modelo en Windows y Linux

En **Agentes**, elige **MrGreen · API directa** para consultar cualquiera de los ocho modelos, o **Claude Code** para usar Lite, Code o Reason con una CLI de confianza. El editor empieza en `mrgreen/lite` sin clave personal. Para conectarte por Claude Code, abre una carpeta de proyecto y pulsa **Elegir ejecutable…**. Cambiar de proveedor restablece los permisos de edición y de adjuntos.

**Revisión local** comprueba el borrador sin iniciar la CLI ni contactar al servicio. Con **Revisar y enviar**, comprueba el destino, el texto y los permisos. Si confirmas una tarea de pago, se abre un diálogo para la clave. La clave se solicita de nuevo en cada tarea, tanto en la API directa como en Claude Code. Puedes detener la tarea en curso desde el panel. Consulta los [límites y permisos por herramienta](desktop.md#elegir-modelo-y-permisos).

## Elegir un modelo en macOS

Puedes comenzar con una tarea breve como «Explica esta función y sugiere una prueba para una entrada vacía». Con **Adjuntar selección** se incluye el fragmento que marques. La tarea incorpora la ruta relativa del archivo en foco si pertenece al proyecto. Revisa el texto y la selección antes de enviar. El servicio puede procesar datos fuera de tu Mac.

**Claude Code.** Al elegir un modelo de MrGreen, BloodCode configura solo el proceso de esa tarea. Usa un ejecutable de confianza. El identificador de modelo queda en las preferencias de la CLI del editor. La clave se pide en el diálogo de cada tarea de Code o Reason. Los modelos que solo admiten Chat Completions se seleccionan en **Entorno**. Una variante desconocida de `mrgreen/` se rechaza antes de iniciar la CLI.

**API directa.** El perfil MrGreen ofrece los ocho alias sin necesidad de instalar una CLI. El botón **Usar conexión** confirma modelo y destino sin hacer una consulta. La clave es propia de la ventana. **Desconectar** elimina la conexión en memoria. Al elegir otro modelo se solicita una nueva confirmación. En Lite el campo de clave queda deshabilitado.

**Flujos.** Para revisar una selección, elige Lite y adjúntala explícitamente. Para una edición elige Code o Reason en Claude Code y revisa los permisos. Una fase de implementación necesita un agente con edición. La salida de una revisión puede compartirse con otra fase previa confirmación.

## Rutas y acceso

| Cliente | Modelo | Solicitud | Autenticación |
| --- | --- | --- | --- |
| Claude Code | Code, Reason | `POST https://api.mrgreen.sh/v1/messages` | Clave de la tarea en `x-api-key` |
| API directa | Siete modelos de pago | `POST https://api.mrgreen.sh/v1/chat/completions` | Bearer por tarea en Windows y Linux o por sesión en macOS |
| Claude Code o API directa | Lite | `POST https://chat.mrgreen.sh/api/bloodcode/v1/messages` | Acceso público a texto |

En Lite se admite una pregunta por consulta, de hasta 10 000 unidades UTF-16 con su contexto. La respuesta se limita a 2 048 tokens. Se comparte la cuota del chat público. La CLI envía también metadatos técnicos y configuración de protocolo. La ruta está diseñada para aceptar solo el texto como entrada del usuario, sin herramientas, lectura de archivos, servidores MCP ni escritura. La API directa omite la credencial. El modo mínimo de Claude exige un valor para iniciar la sesión y recibe el marcador público `bloodcode-public`, que no concede acceso a los modelos de pago.

Si la ruta aún no está activa o se agota la cuota, la consulta puede fallar. El editor no la reenvía a un modelo de pago. Puedes abrir [el chat web](https://chat.mrgreen.sh/) y escribir allí la pregunta. Para los modelos de pago, comprueba tu clave de MrGreen, el modelo, el saldo y la versión de Claude Code.

## Aislamiento de credenciales

El adaptador de Claude usa [el modo mínimo de la CLI](https://code.claude.com/docs/en/cli-reference) junto con `--restricted`, `--no-session-persistence` y `--strict-mcp-config`. Inicia el proceso con un entorno nuevo, fija la [URL del proveedor y la clave de API](https://code.claude.com/docs/en/env-vars) y excluye los servidores MCP del editor. La clave queda disponible para el ejecutable y puede ser visible para procesos con permisos suficientes en el equipo. Los argumentos incluyen la tarea, sin la clave solicitada por el editor. La aplicación descarta los diagnósticos de la CLI en esta modalidad y oculta coincidencias literales con la clave antes de compartir resultados. Evita incluir secretos en el texto, la selección o el modelo.

La API directa usa la entrada privada de curl y destinos HTTPS fijos. En Windows y Linux el cliente nativo entrega la configuración por la entrada estándar de curl. El proceso recibe un entorno mínimo, sin claves ni configuración de proxy heredadas. Una conexión de pago nunca se convierte automáticamente en una consulta anónima. El editor no copia las credenciales entre la API directa y Claude Code. Otros perfiles conservan su configuración.

## Decisión y verificación del 1 de enero de 2027 UTC

En la versión 0.5.0, Lite tiene la menor tarifa de referencia del [catálogo](https://docs.mrgreen.sh/#models). Se separa su ruta de la API autenticada para mantener la cuota anónima en el servidor y evitar distribuir una clave compartida. El cambio se limita a los modelos elegidos explícitamente. Para volver al comportamiento anterior, desconecta MrGreen y deja vacío el modelo de Claude Code. Revisa el catálogo y los permisos del servidor antes de incorporar otro alias público.

Las tres plataformas comparten el catálogo y el enrutamiento en [mrgreen.blood](../src/mrgreen.blood) y las solicitudes y respuestas de la API en [transport.blood](../src/transport.blood). En Windows y Linux, [agents.blood](../desktop/native/agents.blood) gestiona los procesos y la cancelación. En macOS la CLI se ejecuta desde [sessions.blood](../src/sessions.blood) y [runner.blood](../src/runner.blood) y la API directa se configura en [connect.blood](../src/connect.blood) y [api_agent.blood](../src/api_agent.blood).

Ejecuta los [controles de compilación](macos.md#compilar-y-probar) con Blood 0.0.28. Las pruebas de MrGreen cubren el catálogo, los destinos, la ausencia de clave, el cambio de modelo, la longitud de la tarea, la exclusión de herramientas y la protección de las salidas. La verificación adicional en macOS usó Claude Code 2.1.352 con respuestas simuladas en loopback. Las pruebas locales no acreditan la disponibilidad del servicio en producción.
