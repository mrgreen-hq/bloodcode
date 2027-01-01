# Gobierno de BloodCode

BloodCode es un proyecto de código disponible. La [licencia](LICENSE) distingue el uso personal del comercial. Quien participe debe seguir el [código de conducta](CODE_OF_CONDUCT.md) y los [términos de contribución](CONTRIBUTING.md#permiso-para-contribuir).

## Decisiones y revisión

1. Cualquier persona puede plantear una necesidad en una incidencia, aportar una reproducción o revisar un PR. Para asuntos de seguridad se sigue el [canal privado](SECURITY.md).
2. Mantenimiento clasifica la propuesta según el [triaje](CONTRIBUTING.md#triaje). Para cambios de arquitectura, permisos o formatos, describe en el PR las opciones estudiadas, la compatibilidad y cómo volver atrás. Conserva la decisión y sus motivos en el documento afectado.
3. Mantenimiento revisa el diff, la evidencia de pruebas y los efectos sobre cada plataforma. Resuelve los desacuerdos explicando en el hilo el motivo para aceptar, pedir cambios o rechazar. Si aparecen datos nuevos, solicita otra revisión en ese hilo. Solo mantenimiento decide la integración.
4. Distribución decide por separado si el cambio forma parte de una versión. Sigue el [procedimiento de publicación](docs/distribution.md#verificación-y-publicación). Una fusión por sí sola no autoriza una etiqueta.

Los [responsables](MAINTAINERS.md) pueden proponer por PR cambios a estas reglas o a los roles. Documenta la necesidad, el alcance y la persona que asume cada función mediante su cuenta. La administración decide la incorporación o retirada. Actualiza la lista y [CODEOWNERS](.github/CODEOWNERS) en la misma revisión. La edición de esos archivos no concede acceso.

La [matriz de OpenSSF](docs/maintainers/baseline.md) distingue los controles comprobados de las brechas que siguen abiertas.

## Acceso a recursos sensibles

- Para solicitar acceso a ramas, configuración de Actions, informes privados o publicación, explica a administración qué tarea lo requiere, el recurso, el permiso mínimo y cuándo termina. Usa el canal privado si el motivo es sensible. Participar en un PR no requiere acceso de escritura.
- Antes de ampliar permisos, administración revisa el historial de contribuciones y revisiones de la persona, su experiencia con el recurso y los posibles conflictos de interés. Verifica identidad y autenticación multifactor, aprueba cada recurso por separado y registra de forma privada cuenta, motivo, alcance, vencimiento y decisión. Concede el rol más limitado disponible. Revisa el acceso al vencer, al cambiar de función y tras cualquier incidente. Revoca lo innecesario y comprueba la revocación.
- Usa identidades individuales y credenciales temporales limitadas al trabajo. Guarda las locales en el almacén seguro del sistema. Si una automatización precisa un secreto persistente, restringe su acceso al entorno que lo usa y guárdalo cifrado en GitHub Actions. Nunca lo copies al árbol, incidencias, salidas de prueba ni registros. No compartas credenciales entre personas.
- Registra responsable y vencimiento de cada credencial sin guardar el valor. Renuévala antes de vencer, sustituye las referencias, comprueba el acceso previsto y revoca la anterior. Ante sospecha de exposición o pérdida de acceso autorizado, revoca primero, revisa el uso registrado, reemplaza lo necesario y avisa por el canal de seguridad.
