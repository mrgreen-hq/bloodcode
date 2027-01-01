# Seguridad de BloodCode

**Comunica las posibles vulnerabilidades en privado a [hello@mrgreen.sh](mailto:hello@mrgreen.sh)** con el asunto **Seguridad de BloodCode**. Evita abrir un issue o una solicitud de cambios pública que revele el problema antes de acordar su divulgación.

## Qué incluir en el primer mensaje

- Versión de BloodCode o commit, procedencia del paquete, sistema operativo y arquitectura.
- Componente afectado y condiciones necesarias para que ocurra el problema.
- Pasos mínimos para observarlo en un proyecto propio con archivos de prueba y credenciales ficticias.
- Comportamiento esperado, resultado observado e impacto posible. Indica si afecta a archivos locales, permisos de edición, datos enviados a un agente o integridad de la descarga.

Limita el mensaje a la información necesaria para evaluar el riesgo. **Omite claves, cookies, datos personales, código privado y registros completos.** Si necesitas compartir material sensible, describe primero qué tipo de evidencia tienes para acordar una forma de entrega.

## Alcance y versiones

Si ya comprobaste el fallo en el [paquete más reciente de tu plataforma](https://github.com/mrgreen-hq/bloodcode/releases), indícalo en el informe. Aceptamos hallazgos en macOS 15 o posterior en Apple Silicon y en las ediciones preliminares de Windows x64 y Ubuntu x64, también en versiones anteriores y compilaciones locales.

Esta política cubre el editor, sus adaptadores de agentes, el proceso de compilación y los paquetes distribuidos por el proyecto. Si el origen parece estar en una herramienta externa, indica también su versión. No necesitas ejecutar una inferencia real ni acceder a servicios o archivos ajenos para enviar un informe.

## Después del informe

El equipo revisará el impacto y podrá pedirte detalles para reproducir el problema. Coordina por el mismo canal la publicación de detalles técnicos y cómo deseas recibir reconocimiento, si corresponde. Cuando haya una corrección publicada, consulta las [notas de la versión](https://github.com/mrgreen-hq/bloodcode/releases) para identificar el paquete actualizado.

Para fallos de funcionamiento sin impacto de seguridad, utiliza el [formulario de errores](https://github.com/mrgreen-hq/bloodcode/issues/new?template=bug.yml).
