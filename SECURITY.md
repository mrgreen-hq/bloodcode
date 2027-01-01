# Seguridad de BloodCode

**Comunica las posibles vulnerabilidades en privado a [hello@mrgreen.sh](mailto:hello@mrgreen.sh)** con el asunto **Seguridad de BloodCode**. Evita abrir un issue o una solicitud de cambios pública que revele el problema antes de acordar su divulgación.

Cuando esté habilitado, el canal preferente será **Report a vulnerability** en [Security → Advisories](https://github.com/mrgreen-hq/bloodcode/security/advisories). Si no aparece o no puedes usarlo, utiliza el correo indicado arriba.

## Qué incluir en el primer mensaje

- Versión de BloodCode o commit, procedencia del paquete, sistema operativo y arquitectura.
- Componente afectado y condiciones necesarias para que ocurra el problema.
- Pasos mínimos para observarlo en un proyecto propio con archivos de prueba y credenciales ficticias.
- Comportamiento esperado, resultado observado e impacto posible. Indica si afecta a archivos locales, permisos de edición, datos enviados a un agente o integridad de la descarga.

Limita el mensaje a la información necesaria para evaluar el riesgo. **Omite claves, cookies, datos personales, código privado y registros completos.** Si necesitas compartir material sensible, describe primero qué tipo de evidencia tienes para acordar una forma de entrega.

## Alcance y versiones

Si ya comprobaste el fallo en el [paquete más reciente de tu plataforma](https://github.com/mrgreen-hq/bloodcode/releases), indícalo en el informe. Aceptamos hallazgos en macOS 15 o posterior en Apple Silicon y en las ediciones preliminares de Windows x64 y Linux x64, también en versiones anteriores y compilaciones locales.

Solo la última versión preliminar publicada para cada plataforma recibe correcciones de seguridad. El soporte de la anterior termina al publicarse la siguiente para esa plataforma. Los informes sobre ediciones anteriores ayudan a comprobar si la vigente está afectada. Consulta el [alcance del soporte](docs/distribution.md#soporte).

Esta política cubre el editor, sus adaptadores de agentes, el proceso de compilación y los paquetes distribuidos por el proyecto. Si el origen parece estar en una herramienta externa, indica también su versión. No necesitas ejecutar una inferencia real ni acceder a servicios o archivos ajenos para enviar un informe.

## Protección de las tareas de agentes

Usa **Agentes → Revisión de seguridad** con **⇧⌘U** en [macOS](docs/macos.md#revisar-una-tarea-antes-de-compartirla) o **Agentes → Revisión local** con **Ctrl+Mayús+U** en [Windows y Linux](docs/desktop.md#revisar-una-tarea-antes-de-compartirla). Puedes añadir indicaciones al borrador sin enviarlo. El envío requiere una confirmación independiente.

Abre proyectos de confianza. Evita carpetas en las que otro proceso pueda reemplazar directorios o archivos durante el guardado. En Windows conserva las bibliotecas junto al ejecutable en una ubicación protegida. En Linux usa las bibliotecas de tu distribución. La configuración de MCP debe apuntar a la ruta absoluta del ejecutable que verificaste.

El editor aplica los controles al enviar, aunque no hayas abierto el menú de revisión.

- **Mensaje y modelo.** Se comprueban el modelo y el texto preparado, incluido el contexto que añade el editor. Se bloquean caracteres nulos, ciertos controles de dirección del texto, cabeceras de claves privadas y patrones habituales de credenciales, como cabeceras de autorización o contraseñas literales. Utiliza el campo protegido de la conexión o de la tarea para tu clave.
- **Archivos.** Se bloquean las selecciones de archivos como `.env`, `.env.example`, `.npmrc`, `credentials.json`, claves y almacenes de certificados, y de rutas con segmentos `.ssh` o `.aws`. En macOS la misma regla limita la lectura del documento por la API. Tras cada lectura, el editor comprueba el nuevo mensaje antes de hacer otra solicitud.
- **Respuestas.** El editor oculta una respuesta si detecta un patrón de riesgo. En macOS espera al final de la CLI, descarta las salidas truncadas y evita transferir respuestas bloqueadas a otros agentes.

Los patrones pueden omitir secretos, información personal y contenido codificado, o bloquear ejemplos inocuos. Revisa siempre el texto, la ruta y el destinatario. Evita pegar contenido real de archivos sensibles en el borrador. Las CLI, sus complementos y los servidores MCP conservan sus propios permisos y pueden leer o transmitir datos fuera de este control. Ocultar una respuesta o detener una tarea no revierte acciones ni retira información ya enviada.

## Después del informe

Contamos los plazos desde la recepción del informe. Los objetivos de respuesta son un acuse en 3 días hábiles y una evaluación inicial en 10 días hábiles. Esta primera valoración indica el impacto conocido, la información que falta y el siguiente paso. Para vulnerabilidades confirmadas, coordinamos la divulgación en un máximo de 90 días naturales desde el informe. Ese plazo se refiere a la comunicación del riesgo y no garantiza una corrección.

Publicamos los avisos mediante [GitHub Security Advisories](https://github.com/mrgreen-hq/bloodcode/security/advisories). Cada aviso identifica las versiones afectadas, las condiciones y el impacto, la versión corregida si existe y cómo reducir el riesgo mientras tanto.

Coordina por el mismo canal la publicación de detalles técnicos y cómo deseas recibir reconocimiento, si corresponde. Cuando haya una corrección publicada, consulta las [notas de la versión](https://github.com/mrgreen-hq/bloodcode/releases) para identificar el paquete actualizado.

Para fallos de funcionamiento sin impacto de seguridad, utiliza el [formulario de errores](https://github.com/mrgreen-hq/bloodcode/issues/new?template=bug.yml).

## Datos de incidentes

[MrGreen Cyber](docs/security-harness.md) prepara borradores con recuentos locales. La edición y los adjuntos quedan bloqueados en ese modo. El texto que escribas a mano, incluida la referencia del caso, puede llegar al modelo si confirmas el envío. Usa referencias seudónimas, archivos de prueba y carpetas aisladas. No incluyas exportaciones reales en ejemplos públicos ni en informes de errores.

El servidor MCP acepta JSON por entrada estándar. Solo el cliente que lo inicia decide qué datos entrega y cómo los almacena. Revisa la configuración del cliente antes de compartir material sensible. Las habilidades orientan al agente y no limitan por sí mismas sus permisos. Una CLI externa se ejecuta con los permisos de tu cuenta.
