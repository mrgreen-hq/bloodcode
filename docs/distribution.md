# Decisión de arquitectura y distribución

## Dos interfaces, un contrato de modelos

El 1 de enero de 2027 UTC se conservó la interfaz nativa de macOS. Su código usa AppKit y Foundation. Los otros sistemas comparten un editor Swing para ofrecer paquetes autónomos con un solo conjunto de pruebas de disco y de agentes. Cada interfaz puede abrir proyectos locales sin red. Esta separación implica mantener dos adaptadores y comprobar el catálogo y los límites en ambos antes de modificar el contrato.

| Área | macOS | Windows y Linux |
| --- | --- | --- |
| Aplicación | [src](../src/main.blood) | [BloodCode](../desktop/src/bloodcode/BloodCode.java) |
| Modelos y clientes | [mrgreen.blood](../src/mrgreen.blood) | [AgentClient](../desktop/src/bloodcode/AgentClient.java) y [AgentHttp](../desktop/src/bloodcode/AgentHttp.java) |
| Distribución | [macos.sh](../scripts/macos.sh) | [build.py](../desktop/build.py) y [package.py](../desktop/package.py) |

## Verificación y publicación

1. Actualiza `VERSION`, el número de compilación y versión de `Info.plist`, el diálogo de macOS, la versión de `serverInfo` en `src/cyber_mcp.blood`, las descargas, el historial y las notas en `docs/releases/`. Ejecuta los [controles locales](../CONTRIBUTING.md#compilar-y-probar). Incluye cambios de documentación en el mismo PR.
2. La [integración continua](../.github/workflows/ci.yml) se activa en PR a `main` con cambios de código, empaquetado o archivos que forman parte de la distribución. Los borradores omiten los trabajos. Linux compila, prueba y empaqueta las dos ediciones portátiles. Windows extrae ese mismo ZIP y abre un archivo de prueba con su lanzador. macOS prueba Blood, compila y verifica la firma local. Las pruebas usan datos sintéticos. El [control local de Cyber](security-harness.md#verificar-una-compilación) comprueba el protocolo en el JAR y el ejecutable de macOS antes de empaquetar las tres habilidades.
3. Una vez revisado el código, integra con un commit de fusión de dos padres. Conserva el árbol probado. Verifica que el commit sea la punta de `main`. Solo con autorización de publicación, crea la etiqueta anotada `vX.Y.Z` sobre ese commit y envíala antes de que expiren los artefactos a los siete días.
4. El [flujo de publicación](../.github/workflows/release.yml) solo se activa para etiquetas de versión. [release.py](../scripts/release.py) coteja el commit y el PR interno, sus padres, el árbol, la rama y la ejecución correcta de los tres trabajos. Descarga los paquetes sin ejecutarlos, verifica el conjunto y el código de Liberica, genera `SHA256SUMS` y crea una versión preliminar. No se reconstruye al fusionar.
5. Comprueba el destino de la etiqueta, el indicador de versión preliminar, las cinco descargas y las sumas desde un directorio limpio. Conserva los enlaces al PR, ejecución y versión.

Ante una discrepancia, detén la publicación y contrasta los archivos y el SHA. Si la ejecución se interrumpe, comprueba si existe un borrador antes de cualquier otro intento. Para corregir un paquete publicado prepara una nueva versión con su propio PR y etiqueta. Conserva las etiquetas existentes. Para volver a una instalación previa, abre su carpeta original después de respaldar los proyectos. El editor no realiza actualizaciones automáticas.
