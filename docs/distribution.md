# Arquitectura y distribución

## Aplicación en Blood y dos interfaces

Desde 0.7.0 las tres ediciones comparten el código Blood de archivos, análisis léxico, catálogo de modelos, transporte, controles de agentes, Cyber y MCP. macOS mantiene AppKit. Windows y Linux usan Tcl/Tk mediante un [puente en C](../desktop/native/bridge.c). Cada interfaz puede abrir proyectos locales sin red. Esta separación implica mantener dos adaptadores y comprobar el catálogo y los límites en ambos antes de modificar el contrato. Consulta el [mapa de la aplicación](architecture.md).

| Área | macOS | Windows y Linux |
| --- | --- | --- |
| Aplicación | [AppKit](../src/main.blood) | [Blood y Tcl/Tk](../desktop/native/main.blood) |
| Agentes | [Clientes](../src/api_agent.blood) | [Adaptador de escritorio](../desktop/native/agents.blood) |
| Distribución | [macos.sh](../scripts/macos.sh) | [build.py](../desktop/build.py) y [package.py](../desktop/package.py) |

## Soporte

El soporte incluye fallos reproducibles y correcciones de seguridad del editor y los paquetes oficiales para macOS 15 o posterior en Apple Silicon, Windows x64 y Linux x64. En cada plataforma se mantiene solo la última versión preliminar publicada. La duración depende del intervalo entre publicaciones para esa plataforma. Al sustituirla termina su soporte, incluidas las correcciones de seguridad. Las correcciones se entregan en una versión nueva. Consulta [Seguridad](../SECURITY.md) para comunicar problemas de cualquier versión.

## Dependencias

1. Antes de incorporar una dependencia, justifica su función y revisa procedencia, licencia de redistribución, mantenimiento, avisos de seguridad y compatibilidad con los tres sistemas. Prefiere bibliotecas del sistema si están disponibles y se pueden probar en destino.
2. Linux usa Tcl/Tk 8.6 de la distribución. Para fijar el mismo compilador entre máquinas, [toolchain.py](../desktop/toolchain.py) y [macos.sh](../scripts/macos.sh) obtienen Blood 0.0.28 desde la versión oficial y comprueban SHA-256 antes de extraerlo. Windows incluye las bibliotecas y recursos de Tcl/Tk 8.6.15 y zlib 1.3.1 del instalador de Python para Windows verificado por [toolchain.py](../desktop/toolchain.py).
3. Antes de publicar, revisa las versiones y los avisos de los proveedores. Si actualizas una dependencia, contrasta el archivo y su huella con el origen, registra el cambio en los scripts de instalación, los [pines revisados](../scripts/agent_supply.py) y los [avisos de terceros](../THIRD_PARTY_NOTICES.md). Comprueba también la huella de los archivos seleccionados en Windows. Para Actions verifica la versión de origen y fija el SHA completo del commit. Ejecuta el [perfil de política](security-harness.md#verificar-una-compilación) y prueba los paquetes afectados. La comprobación local detecta desvíos de los pines, sin consultar avisos nuevos.

## Verificación y publicación

1. Actualiza `VERSION`, el número de compilación y versión de `Info.plist`, el diálogo de macOS, las versiones de `desktop/native/main.blood` y `desktop/native/package.blood`, la versión de `serverInfo` en `src/cyber_mcp.blood`, las descargas, el historial y las notas en `docs/releases/`. Ejecuta los [controles locales](../CONTRIBUTING.md#compilar-y-probar). Incluye los cambios de documentación en el mismo PR.
2. La [integración continua](../.github/workflows/ci.yml) prueba los PR a `main` que modifican código, empaquetado o entradas de la distribución una vez que dejan de ser borradores. Los tres trabajos compilan y prueban Blood en el sistema de destino. Linux prueba además las vistas con Xvfb. Windows y Linux extraen sus respectivos paquetes y comprueban archivos, versión, una sesión MCP y la ventana real. macOS comprueba la firma local y el protocolo sobre la aplicación que incluye en el ZIP. El [control de Cyber](security-harness.md#verificar-una-compilación) emplea datos sintéticos.
3. Una vez revisado el código, integra con un commit de fusión de dos padres. Conserva el árbol probado. Verifica que el commit sea la punta de `main`. Solo con autorización de publicación, crea la etiqueta anotada `vX.Y.Z` sobre ese commit y envíala antes de que expiren los artefactos a los siete días.
4. El [flujo de publicación](../.github/workflows/release.yml) solo se activa para etiquetas de versión. [release.py](../scripts/release.py) coteja el commit y el PR interno, sus padres, el árbol, la rama y la ejecución correcta de los tres trabajos. Descarga los paquetes sin ejecutarlos, comprueba el archivo correspondiente a cada plataforma, genera `SHA256SUMS` y crea una versión preliminar. No se reconstruye al fusionar.
5. Comprueba el destino de la etiqueta, el indicador de versión preliminar, los tres paquetes y las sumas del manifiesto desde un directorio limpio. Conserva los enlaces al PR, ejecución y versión.

Ante una discrepancia, detén la publicación y contrasta los archivos y el SHA. Si la ejecución se interrumpe, comprueba si existe un borrador antes de cualquier otro intento. Para corregir un paquete publicado prepara una nueva versión con su propio PR y etiqueta. Conserva las etiquetas existentes. Para volver a una instalación previa, abre su carpeta original después de respaldar los proyectos. El editor no realiza actualizaciones automáticas.
