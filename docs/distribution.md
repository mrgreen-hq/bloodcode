# Arquitectura y distribución

## Aplicación en Blood y dos interfaces

Desde 0.7.0 las tres ediciones comparten el código Blood de archivos, análisis léxico, catálogo de modelos, transporte, controles de agentes, Cyber y MCP. macOS mantiene AppKit. Windows y Los tres trabajos compilan y prueban Blood en el sistema de destino. Linux prueba además las vistas con Xvfb. Windows y Linux extraen sus respectivos paquetes y comprueban archivos, versión, una sesión MCP y la ventana real. macOS comprueba la firma local y el protocolo sobre la aplicación que incluye en el ZIP. El [control de Cyber](security-harness.md#verificar-una-compilación) emplea datos sintéticos.
3. Una vez revisado el código, integra con un commit de fusión de dos padres. Conserva el árbol probado. Verifica que el commit sea la punta de `main`. Solo con autorización de publicación, crea la etiqueta anotada `vX.Y.Z` sobre ese commit y envíala antes de que expiren los artefactos a los siete días.
4. El [flujo de publicación](../.github/workflows/release.yml) solo se activa para etiquetas de versión. [release.py](../scripts/release.py) coteja el commit y el PR interno, sus padres, el árbol, la rama y la ejecución correcta de los tres trabajos. Descarga los paquetes sin ejecutarlos, comprueba el archivo correspondiente a cada plataforma, genera `SHA256SUMS` y crea una versión preliminar. No se reconstruye al fusionar.
5. Comprueba el destino de la etiqueta, el indicador de versión preliminar, los tres paquetes y el manifiesto y las sumas desde un directorio limpio. Conserva los enlaces al PR, ejecución y versión.

Ante una discrepancia, detén la publicación y contrasta los archivos y el SHA. Si la ejecución se interrumpe, comprueba si existe un borrador antes de cualquier otro intento. Para corregir un paquete publicado prepara una nueva versión con su propio PR y etiqueta. Conserva las etiquetas existentes. Para volver a una instalación previa, abre su carpeta original después de respaldar los proyectos. El editor no realiza actualizaciones automáticas.

## Comprobar una descarga

Antes de extraer el paquete, descarga también `SHA256SUMS` de la [misma versión](https://github.com/mrgreen-hq/bloodcode/releases) en una carpeta limpia. Busca una única línea con el nombre exacto del paquete. Compara los 64 dígitos hexadecimales de la primera columna con la salida de tu sistema. Estos ejemplos corresponden a 0.7.0.

```sh
# Linux
sha256sum BloodCode-0.7.0-linux-x64.tar.gz
# macOS
shasum -a 256 BloodCode-0.7.0-macos-arm64.zip
```

```powershell
Get-FileHash -Algorithm SHA256 .\BloodCode-0.7.0-windows-x64.zip
```

La [preliminar 0.7.0](https://github.com/mrgreen-hq/bloodcode/releases/tag/v0.7.0) solo incluye los tres paquetes y el manifiesto. Una coincidencia de sumas detecta diferencias con el manifiesto. Si alguien sustituye ambos archivos, esta comparación por sí sola no acredita el origen.

### Verificar el emisor y los archivos

Para versiones con atestación de procedencia, usa una [CLI de GitHub](https://cli.github.com/manual/gh_attestation_verify) actualizada y autenticada. En una consola Bash sustituye `X.Y.Z` por la versión publicada y usa el sufijo de tu paquete. El repositorio esperado es `mrgreen-hq/bloodcode` y el único flujo de promoción es `.github/workflows/release.yml` de la etiqueta elegida. Comprueba también el inventario correspondiente.

```sh
repo=mrgreen-hq/bloodcode
version=X.Y.Z
tag="v$version"
file="BloodCode-$version-linux-x64.tar.gz"
for asset in "$file" SHA256SUMS "$file.cdx.json"
do
  gh attestation verify "$asset" --repo "$repo" \
    --signer-workflow "$repo/.github/workflows/release.yml" \
    --source-ref "refs/tags/$tag" || exit 1
done
```

Para verificar el archivo de atestación descargado, añade `--bundle provenance.sigstore.json` al comando de verificación. Si conoces el SHA completo del commit de fusión revisado por una vía independiente, añade también `--source-digest` seguido de ese SHA.

Si GitHub indica **Immutable**, comprueba además la [atestación de la versión](https://cli.github.com/manual/gh_release_verify) y [cada archivo descargado](https://cli.github.com/manual/gh_release_verify-asset) con las mismas variables.

```sh
gh release verify "$tag" --repo "$repo" || exit 1
for asset in "$file" SHA256SUMS "$file.cdx.json" provenance.sigstore.json
do
  gh release verify-asset "$tag" "$asset" --repo "$repo" || exit 1
done
```

GitHub genera esa segunda atestación para las [versiones inmutables](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases). Activar la opción no protege retroactivamente las entregas anteriores. Si falla una comprobación, falta un archivo anunciado o difieren el repositorio, el flujo o la referencia, detente antes de ejecutar el editor y consulta [Seguridad](../SECURITY.md).

## Qué verifica el flujo de entrega

El [CI](../.github/workflows/ci.yml) informa el resultado de `verify` en los PR listos a `main`. El trabajo `changes` compara con Git el árbol de fusión del PR y su base. Para manuales, imágenes de documentación y plantillas comprueba el repositorio sin compilar. Las notas de versión, los avisos incluidos en los paquetes y las rutas desconocidas requieren las tres compilaciones. Un resultado correcto solo de documentación no permite publicar.

Para publicar, [release.py](../scripts/release.py) exige los cinco trabajos correctos y los pasos de compilación, prueba y almacenamiento de los tres paquetes. Comprueba la etiqueta, el PR interno, la punta de `main` y que el árbol integrado coincida con el de la rama probada. Descarga los tres artefactos de la misma ejecución sin ejecutarlos ni recompilar.

La [acción de atestación](https://github.com/actions/attest/releases/tag/v4.2.2) vincula las huellas de los tres paquetes, `SHA256SUMS` y los tres inventarios con la identidad del flujo de **promoción** y la referencia etiquetada. La compilación ocurrió en el CI del PR. La atestación no demuestra por sí sola cómo se compilaron los binarios, que el proceso sea reproducible ni que el software esté libre de defectos. Para revisar el origen de la compilación, contrasta el PR y sus tres trabajos con la ejecución que los promovió.

El flujo verifica los siete archivos con el mismo bundle, crea un borrador preliminar y adjunta los siete junto a `provenance.sigstore.json`. Antes de publicar coteja los ocho nombres y huellas devueltos por GitHub y vuelve a consultar la etiqueta y `main`. Si el proceso se interrumpe tras la creación, inspecciona el borrador antes de actuar. Tras la publicación comprueba los ocho archivos desde una carpeta limpia.

## Inventarios y actualizaciones

Cada paquete lleva asociado un [inventario de software](../scripts/sbom.py) en CycloneDX 1.6 JSON. Se conserva el nombre completo del paquete y se añade `.cdx.json`, según la [convención SBOM Everywhere](https://github.com/ossf/sbom-everywhere/blob/main/reference/sbom_naming.md). El inventario registra la huella del paquete y las dependencias distribuidas según las entradas de compilación revisadas. Blood se incorpora en los tres ejecutables. Windows incluye además Tcl, Tk y zlib. Linux depende de Tcl/Tk del sistema. El inventario no inspecciona bibliotecas instaladas por la persona usuaria.

Los inventarios y [avisos de terceros](../THIRD_PARTY_NOTICES.md) parten de [components.json](../scripts/components.json). Al cambiar una dependencia, actualiza sus datos y textos de licencia. Regenera y verifica los avisos con estos comandos.

```sh
python3 -B scripts/sbom.py --write-notices
python3 -B scripts/sbom.py
python3 -B scripts/agent_supply.py
python3 -B -m unittest discover -s scripts
```

[Dependabot](../.github/dependabot.yml) agrupa las propuestas de actualización de GitHub Actions cada semana. Revisa a mano los pines de Blood y Tcl/Tk, incluido zlib en Windows, en [agent_supply.py](../scripts/agent_supply.py) y los scripts que los usan. Las pruebas cotejan los avisos y el contenido del inventario. En Windows se comprueban las huellas de las DLL del paquete extraído. Consulta los [ajustes pendientes de aprobación](maintainers/repo-settings.md) para las protecciones de ramas, etiquetas y versiones.
