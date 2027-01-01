# MrGreen en BloodCode

Esta página detalla la edición de macOS. Para las claves por tarea y las diferencias de los clientes portátiles, consulta [Windows y Linux](desktop.md).

## Elegir un modelo

Puedes comenzar con una tarea breve como «Explica esta función y sugiere una prueba para una entrada vacía». Con **Adjuntar selección** se incluye el fragmento que marques. La tarea incorpora la ruta relativa del archivo en foco si pertenece al proyecto. Revisa el texto y la selección antes de enviar. El servicio puede procesar datos fuera de tu Mac.

**Claude Code.** Al elegir un modelo de MrGreen, BloodCode configura solo el proceso de esa tarea. Usa un ejecutable de confianza. El identificador de modelo queda en las preferencias de la CLI del editor. La clave se pide en el diálogo de cada tarea de Code o Reason. Los modelos que solo admiten Chat Completions se seleccionan en **Entorno**. Una variante desconocida de `mrgreen/` se rechaza antes de iniciar la CLI.

**API directa.** El perfil MrGreen ofrece los ocho alias sin necesidad de instalar una CLI. El botón **Usar conexión** confirma modelo y destino sin hacer una consulta. La clave es propia de la ventana. **Desconectar** elimina la conexión en memoria. Al elegir otro modelo se solicita una nueva confirmación. En Lite el campo de clave queda deshabilitado.

**Flujos.** Para revisar una selección, elige Lite y adjúntala explícitamente. Para una edición elige Code o Reason en Claude Code y revisa los permisos. Una fase de implementación necesita un agente con edición. La salida de una revisión puede compartirse con otra fase previa confirmación.

## Rutas y acceso

| Cliente | Modelo | Solicitud | Autenticación |
| --- | --- | --- | --- |
| Claude Code | Code, Reason | `POST https://api.mrgreen.sh/v1/messages` | Clave de la tarea en `x-api-key` |
| API directa | Siete modelos de pago | `POST https://api.mrgreen.sh/v1/chat/completions` | Clave de sesión en Bearer |
| Claude Code o API directa | Lite | `POST https://chat.mrgreen.sh/api/bloodcode/v1/messages` | Acceso público a texto |

En Lite se admite una pregunta por consulta, de hasta 10 000 unidades UTF-16 con su contexto. La respuesta se limita a 2 048 tokens. Se comparte la cuota del chat público. La CLI envía también metadatos técnicos y configuración de protocolo. La ruta está diseñada para aceptar solo el texto como entrada del usuario, sin herramientas, lectura de archivos, servidores MCP ni escritura. La API directa omite la credencial. El modo mínimo de Claude exige un valor para iniciar la sesión y recibe el marcador público `bloodcode-public`, que no concede acceso a los modelos de pago.

Si la ruta aún no está activa o se agota la cuota, la consulta puede fallar. El editor no la reenvía a un modelo de pago. Puedes abrir [el chat web](https://chat.mrgreen.sh/) y escribir allí la pregunta. Para los modelos de pago, comprueba tu clave de MrGreen, el modelo, el saldo y la versión de Claude Code.

## Aislamiento de credenciales

El adaptador de Claude usa [el modo mínimo de la CLI](https://code.claude.com/docs/en/cli-reference) junto con `--restricted`, `--no-session-persistence` y `--strict-mcp-config`. Inicia el proceso con un entorno nuevo, fija la [URL del proveedor y la clave de API](https://code.claude.com/docs/en/env-vars) y excluye los servidores MCP del editor. La clave queda disponible para el ejecutable y puede ser visible para procesos con permisos suficientes en el equipo. Los argumentos incluyen la tarea, sin la clave solicitada por el editor. La aplicación descarta los diagnósticos de la CLI en esta modalidad y oculta coincidencias literales con la clave antes de compartir resultados. Evita incluir secretos en el texto, la selección o el modelo.

La API directa usa la entrada privada de curl y destinos HTTPS fijos. Una conexión de pago nunca se convierte automáticamente en una consulta anónima. El editor no copia las credenciales entre la API directa y Claude Code. Otros perfiles conservan su configuración.

## Decisión y verificación del 1 de enero de 2027 UTC

En la versión 0.5.0, Lite tiene la menor tarifa de referencia del [catálogo](https://docs.mrgreen.sh/#models). Se separa su ruta de la API autenticada para mantener la cuota anónima en el servidor y evitar distribuir una clave compartida. El cambio se limita a los modelos elegidos explícitamente. Para volver al comportamiento anterior, desconecta MrGreen y deja vacío el modelo de Claude Code. Revisa el catálogo y los permisos del servidor antes de incorporar otro alias público.

El catálogo y los argumentos viven en [mrgreen.blood](../src/mrgreen.blood), la ejecución de la CLI en [sessions.blood](../src/sessions.blood) y [runner.blood](../src/runner.blood), y la API directa en [connect.blood](../src/connect.blood), [transport.blood](../src/transport.blood) y [api_agent.blood](../src/api_agent.blood).

Ejecuta los [controles de compilación](macos.md#compilar-y-probar) con Blood 0.0.28. Las pruebas de MrGreen cubren el catálogo, los destinos, la ausencia de clave, el cambio de modelo, la longitud de la tarea, la exclusión de herramientas y la protección de las salidas. La verificación adicional en macOS usó Claude Code 2.1.352 con respuestas simuladas en loopback. Las pruebas locales no acreditan la disponibilidad del servicio en producción.
