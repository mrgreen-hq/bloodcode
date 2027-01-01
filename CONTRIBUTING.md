![BloodCode · Guía de contribución](docs/assets/contribute.svg)

Gracias por probar BloodCode. Para informar de un fallo, empieza con un [ejemplo reproducible](https://github.com/mrgreen-hq/bloodcode/issues/new/choose) que use archivos inventados. Para una vulnerabilidad, sigue la [política de seguridad](SECURITY.md). Revisa también el [código de conducta](CODE_OF_CONDUCT.md).

## Preparar un cambio

1. Comprueba si ya hay una incidencia. Si vas a cambiar una interfaz, el formato de almacenamiento o un permiso, explica primero cómo afectaría a proyectos existentes.
2. Crea una bifurcación en GitHub y una rama corta desde `main`. Agrupa código, pruebas, manual y nota de cambios en el mismo PR. Usa una identidad de Git que quieras hacer pública.
3. Reproduce el fallo antes de modificar el código. Incluye el caso de error además del comportamiento normal. Para agentes usa transportes simulados, mensajes inventados y ejecutables de prueba. Las pruebas no necesitan claves ni consultas reales.
4. Comprueba el cambio localmente. Abre el PR como borrador mientras iteras. Describe riesgos, cómo probar y qué sistemas verificaste. Márcalo listo cuando termine tu revisión.

Consulta [quién revisa](MAINTAINERS.md) y [cómo se toman las decisiones](GOVERNANCE.md).

## Triaje

Mantenimiento comprueba si el informe contiene datos sensibles, busca duplicados y pide una reproducción o un ejemplo de uso. Si hay riesgo de seguridad, continúa por el [canal privado](SECURITY.md). Para dudas de uso consulta [SUPPORT.md](SUPPORT.md).

Usa una etiqueta de tipo (`bug` o `enhancement`) y una de área, la del componente que necesita el cambio. El [catálogo de etiquetas](.github/labels.yml) recoge los nombres propuestos. Si falta información imprescindible, indica qué dato se necesita. Si pasan 7 días desde la petición sin recibirlo, cierra explicando el motivo. Se puede reabrir al recibir el dato.

Para aceptar una petición de mejora, identifica una tarea concreta que el editor no resuelva bien, un resultado que se pueda probar y el impacto en las plataformas, la privacidad y el mantenimiento. Explica la decisión. Aceptar la petición permite trabajar en ella sin comprometer una fecha de entrega.

## Contribuciones asistidas por IA

Se permite usar IA. Indica en el PR qué partes preparaste con su ayuda y cómo verificaste el resultado. Una persona debe entender el cambio completo, comprobar los derechos sobre el material aportado, probarlo y responder por él. No envíes datos privados ni informes de seguridad a un asistente.

## Pruebas e integración continua

Todo cambio relevante de comportamiento, permisos, compilación o distribución debe añadir o actualizar pruebas automáticas. Incluye el caso normal, el fallo y, cuando corresponda, una regresión que falle antes de la corrección. Para cambios solo de texto comprueba los enlaces y ejemplos. Ejecuta los controles locales antes de subir la rama y repítelos si cambias el árbol.

En los PR a `main`, el [CI](.github/workflows/ci.yml) omite las pruebas en borrador. Al abrir, actualizar, reabrir o pasar a revisión, los cambios de código, scripts, workflows, notas de versión o entradas de los paquetes requieren los tres trabajos de plataforma. Una corrección de texto fuera de esas rutas puede quedar sin compilación. Comprueba los resultados de la última revisión antes de integrar y explica en el PR qué pruebas faltan.

## Estilo

Sigue [EditorConfig](.editorconfig) y el archivo que estés editando. Usa UTF-8, finales LF y cuatro espacios en código. Consulta la [arquitectura](docs/architecture.md) antes de cruzar una capa.

- **Blood**. Conserva `namespace bloodcode`, funciones en `snake_case`, tipos como `Tint`, constantes en mayúsculas y servicios explícitos en `needs`. Mira [lex.blood](src/lex.blood) y [disk.blood](src/disk.blood).
- **Tcl**. Agrupa el estado de la vista en un espacio de nombres, usa `variable`, procedimientos como `makeSearch` y listas para enlazar argumentos a eventos. Sigue el [editor](desktop/native/editor.tcl) y comunica las acciones a Blood mediante `emit`.
- **Python**. Usa funciones en `snake_case`, constantes en mayúsculas, `pathlib.Path` y argumentos separados al lanzar procesos, como en [build.py](desktop/build.py). Mantén los controles comunes compatibles con Python 3.9 y la biblioteca estándar. Las pruebas usan `unittest`.

## Compilar y probar

Ejecuta los comandos desde la raíz del repositorio con Python 3.9 o posterior. En Windows puedes sustituir `python3` por `py -3`. Los controles comunes son locales.

```sh
python3 scripts/check.py
python3 -B -m unittest discover -s scripts
python3 -B -m unittest discover -s desktop
git diff --check
```

### Windows y Linux

Las compilaciones usan Blood 0.0.28 y Clang 16 o posterior. [toolchain.py](desktop/toolchain.py) descarga y verifica el compilador para tu plataforma y los recursos de Tcl/Tk 8.6.15 para Windows. Necesita `curl` y `tar`. Usa una ruta nueva fuera del repositorio. Después, [build.py](desktop/build.py) trabaja sin conexión.

#### Linux x64

En Ubuntu 24.04 instala las herramientas y ejecuta las pruebas. Si usas otra distribución, ajusta los nombres de los paquetes.

```sh
sudo apt install clang-18 lld-18 tk8.6 xvfb xauth fonts-dejavu-core curl
tools="$(mktemp -d)/native"
python3 -B desktop/toolchain.py --output "$tools"
export BLOOD="$tools/compiler/blood" BLOOD_CC=clang-18
python3 -B desktop/build.py --test
xvfb-run -a wish8.6 desktop/tests/editor.tcl
xvfb-run -a wish8.6 desktop/tests/agents.tcl
python3 -B desktop/package.py --version "$(cat VERSION)" --compiler-dir "$tools/compiler"
tar -xzf "build/dist/BloodCode-$(cat VERSION)-linux-x64.tar.gz" -C "$tools"
xvfb-run -a python3 -B scripts/security.py --profile desktop --package "$tools/BloodCode"
```

#### Windows x64

Instala LLVM con `clang.exe` y `lld-link.exe`, las herramientas de Visual Studio para C++ y el SDK de Windows. En una consola de desarrollo x64 con PowerShell 7 y Python en la ruta, ejecuta los comandos desde el repositorio.

```powershell
$tools = Join-Path $env:TEMP ("bloodcode-" + [guid]::NewGuid())
$env:PYTHONUTF8 = "1"
python -B desktop/toolchain.py --output $tools
$env:BLOOD = "$tools\compiler\bin\blood.exe"
$env:BLOOD_CC = (Get-Command clang.exe).Source
python -B desktop/build.py --test
$version = (Get-Content VERSION -Raw).Trim()
python -B desktop/package.py --version $version --compiler-dir "$tools\compiler" --tk-dir "$tools\tk"
Expand-Archive "build/dist/BloodCode-$version-windows-x64.zip" "$tools\Editor test"
python -B scripts/security.py --profile desktop --package "$tools\Editor test\BloodCode"
```

Los dos paquetes aceptan `--smoke-test` para abrir la interfaz, probar la edición con texto Unicode, abrir Cyber y salir. Prueba también crear un archivo, guardar una copia y detectar una edición externa al guardar. En Windows ejecuta la aplicación extraída con sus bibliotecas. Consulta la [guía de instalación](docs/desktop.md).

### macOS

Se necesitan macOS 15 o posterior, Apple Silicon y las herramientas de línea de comandos de Xcode. Elige un compilador Blood 0.0.28 con sus archivos de distribución o deja que el script descargue el archivo oficial con SHA-256 fijado.

```sh
scripts/macos.sh
open build/BloodCode.app
```

Para usar una instalación local, mantén el compilador fuera del repositorio. Blood recorre las carpetas del proyecto y puede interpretar sus propias migraciones como fuentes de la aplicación. Ejecuta `BLOOD=/ruta/a/blood scripts/macos.sh`. El [manual nativo](docs/macos.md#compilar-y-probar) detalla los comandos individuales.

## Criterios de revisión

- Mantén la edición local independiente de la red y respeta el contenido sin guardar. En cambios de disco comprueba archivos externos, enlaces, codificación y fechas de modificación.
- Revisa las dos implementaciones cuando cambien los modelos. Una ruta desconocida debe fallar antes de enviar datos. Comprueba cancelación, límites, permisos y ausencia de claves en registros.
- Si actualizas dependencias, verifica su procedencia y licencia. Actualiza las versiones, sumas, avisos y pruebas correspondientes. Fija las acciones externas por SHA completo y limita los permisos al trabajo que los necesita.
- En cambios visuales incluye una captura con datos de ejemplo. En cambios de distribución sigue la [guía de entregas](docs/distribution.md). Las etiquetas de publicación quedan a cargo de los responsables del proyecto.

## Permiso para contribuir

BloodCode tiene una [licencia de uso personal y comercial por separado](LICENSE). Al enviar una contribución para incorporarla al proyecto, declaras que tienes derecho a aportarla. Conservas tu autoría y otorgas a los titulares de BloodCode una licencia no exclusiva, mundial, gratuita, irrevocable y por toda la vigencia de los derechos para reproducir, modificar, distribuir y sublicenciar tu contribución dentro de BloodCode, incluidas las versiones comerciales. Identifica cualquier código de terceros y sus términos. Si necesitas autorización de tu empleador, obtenla antes de enviar el cambio.

## Cambios en MrGreen Cyber

Mantén el mismo contrato en las dos implementaciones y prueba datos sintéticos tanto válidos como inválidos. Comprueba el rechazo de claves duplicadas, límites y controles de adjuntos, la ausencia de texto original en los recuentos y la cancelación de un reemplazo de borrador. Actualiza las habilidades y el [manual de Cyber](docs/security-harness.md) junto con el código. Incluye en el PR los resultados de los perfiles de seguridad que hayas ejecutado sin subir los recibos locales ni datos de incidentes.
