# BloodCode frente a OSPS Baseline

Esta revisión compara [la base de 0.7.0](https://github.com/mrgreen-hq/bloodcode/tree/89af29b8f01301af3c85dbdc49edf001f9d8cab0) con el árbol que incorpora estas guías. Aplica los [64 controles de OpenSSF, versión 2026.08.28](https://baseline.openssf.org/versions/2026-08-28) a las tres ediciones preliminares. Cada control aparece una vez, en el nivel que lo introduce. La columna **Antes** corresponde a la base. **Con guías** evalúa la propuesta si se adopta. Los enlaces relativos muestran la evidencia o el punto en el que falta el control.

- **Cumple** exige evidencia del requisito completo. En los controles documentales basta la política o guía exigida.
- **Parcial** identifica una parte verificable y una brecha concreta. No suma al cumplimiento.
- **No cumple** incluye los casos sin evidencia suficiente en el repositorio. Una instrucción escrita no demuestra que GitHub aplique un bloqueo ni que una versión publicada incluya un archivo.
- **No aplica** indica que falta la condición de partida del control.

BloodCode es **código disponible**. Las restricciones de uso y redistribución de la [licencia](../../LICENSE) impiden satisfacer los dos controles de libertad de uso y distribución del nivel 1 y obtener la [insignia OpenSSF Best Practices](https://www.bestpractices.dev/es/criteria/0). Los recuentos no acreditan un nivel ni una certificación.

## Recuento por nivel

Las columnas «Parcial», «No cumple» y «No aplica» describen el árbol con las guías.

| Nivel | Cumple antes | Cumple con guías | Parcial | No cumple | No aplica | Controles |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 14 | 14 | 3 | 6 | 1 | 24 |
| 2 | 5 | 12 | 5 | 2 | 0 | 19 |
| 3 | 3 | 10 | 1 | 9 | 1 | 21 |
| **Total** | **22** | **36** | **9** | **17** | **2** | **64** |

Para repetir la revisión, compara cada enlace con su versión en la base con `git show 89af29b:SECURITY.md` o la ruta del archivo que corresponda. Consulta `git log` para las autorías y fechas, y `git ls-files` para localizar las salidas generadas y revisar los formatos binarios. Antes de actualizar la matriz, contrasta los controles operativos con la configuración efectiva y los [archivos publicados](https://github.com/mrgreen-hq/bloodcode/releases/tag/v0.7.0). Mantén por separado los resultados de cada edición evaluada.

## Nivel 1

| Control | Antes | Con guías | Evidencia y brecha |
| --- | --- | --- | --- |
| OSPS-AC-01.01 | No cumple | No cumple | [Acceso](../../GOVERNANCE.md#acceso-a-recursos-sensibles). Falta acreditar que el sistema exija autenticación multifactor para los recursos sensibles. |
| OSPS-AC-02.01 | No cumple | No cumple | [Altas](../../GOVERNANCE.md#acceso-a-recursos-sensibles). Falta comprobar la asignación manual o el permiso mínimo por defecto, incluidos los accesos heredados. |
| OSPS-AC-03.01 | No cumple | No cumple | [Flujo de PR](../../CONTRIBUTING.md). Falta una regla que impida escribir directamente en `main`. |
| OSPS-AC-03.02 | No cumple | No cumple | [Rama principal](https://github.com/mrgreen-hq/bloodcode/branches). Falta acreditar el bloqueo o la confirmación obligatoria de borrado. |
| OSPS-BR-01.01 | Cumple | Cumple | El [CI](../../.github/workflows/ci.yml) evita insertar texto del PR en comandos. La [promoción](../../scripts/release.py) valida versión, referencia y origen, y pasa argumentos separados. |
| OSPS-BR-01.03 | Parcial | Parcial | [PR en lectura](../../.github/workflows/ci.yml), sin credenciales persistentes. Falta proteger las etiquetas que seleccionan el [flujo con escritura](../../.github/workflows/release.yml). |
| OSPS-BR-03.01 | Parcial | Parcial | Los [canales web](../../README.md) usan HTTPS. El [correo de seguridad](../../SECURITY.md) no acredita cifrado obligatorio en todo el trayecto. |
| OSPS-BR-03.02 | Cumple | Cumple | Las [descargas oficiales](../../README.md#descargas) usan HTTPS en GitHub Releases. Este control cubre el transporte. |
| OSPS-BR-07.01 | Parcial | Parcial | [Exclusiones de Git](../../.gitignore) para archivos de entorno y registros. Falta detectar secretos en otros archivos y bloquear su envío. |
| OSPS-DO-01.01 | Cumple | Cumple | [Primeros pasos](../../README.md), [macOS](../macos.md), [Windows y Linux](../desktop.md), [agentes](../mrgreen.md) y [Cyber](../security-harness.md). |
| OSPS-DO-02.01 | Cumple | Cumple | La [guía](../../CONTRIBUTING.md) enlaza al [formulario de errores](../../.github/ISSUE_TEMPLATE/bug.yml), que pide pasos, entorno y resultado. |
| OSPS-GV-02.01 | Cumple | Cumple | El [formulario de mejoras](../../.github/ISSUE_TEMPLATE/feature.yml) permite debatir públicamente obstáculos y propuestas en [Issues](https://github.com/mrgreen-hq/bloodcode/issues). |
| OSPS-GV-03.01 | Cumple | Cumple | La [guía de contribución](../../CONTRIBUTING.md) explica cómo preparar, probar y presentar cambios. |
| OSPS-LE-02.01 | No cumple | No cumple | La [licencia del código](../../LICENSE) limita el uso comercial y la redistribución. Incumple los criterios de la OSI y la FSF. |
| OSPS-LE-02.02 | No cumple | No cumple | Las mismas [restricciones](../../LICENSE) alcanzan a las aplicaciones distribuidas en los tres sistemas. |
| OSPS-LE-03.01 | Cumple | Cumple | El archivo [LICENSE](../../LICENSE) está en la raíz del repositorio. |
| OSPS-LE-03.02 | Cumple | Cumple | La licencia cubre las aplicaciones y se copia al empaquetar [macOS](../../scripts/macos.sh) y [Windows y Linux](../../desktop/package.py). |
| OSPS-QA-01.01 | Cumple | Cumple | El [repositorio público](https://github.com/mrgreen-hq/bloodcode) tiene una URL estable, usada en la [guía](../../CONTRIBUTING.md). |
| OSPS-QA-01.02 | Cumple | Cumple | El [historial de Git](https://github.com/mrgreen-hq/bloodcode/commits/main/) conserva cambios, autorías y fechas desde la importación inicial. |
| OSPS-QA-02.01 | Cumple | Cumple | Los manifiestos de [macOS](../../package.blood), [escritorio](../../desktop/native/package.blood) e [icono](../../icon/package.blood) declaran los enlaces nativos. No hay paquetes Blood externos. Las [bibliotecas cargadas en ejecución](../../desktop/native/bridge.c) figuran en los [avisos](../../THIRD_PARTY_NOTICES.md). |
| OSPS-QA-04.01 | No aplica | No aplica | [Escritorio](../../desktop/build.py) y [macOS](../../scripts/macos.sh) se compilan desde este mismo repositorio. No hay otros repositorios de código propio que enumerar. |
| OSPS-QA-05.01 | Cumple | Cumple | En el [árbol de fuentes](https://github.com/mrgreen-hq/bloodcode/tree/89af29b8f01301af3c85dbdc49edf001f9d8cab0) no se versionan ejecutables generados. Git [excluye las salidas](../../.gitignore). |
| OSPS-QA-05.02 | Cumple | Cumple | Los binarios versionados son [imágenes](../assets/desktop.png) e [iconos](../../resources/BloodCode.icns), recursos gráficos admitidos por el control. |
| OSPS-VM-02.01 | Cumple | Cumple | [Seguridad](../../SECURITY.md) identifica un contacto específico para informes de vulnerabilidad. |

## Nivel 2

| Control | Antes | Con guías | Evidencia y brecha |
| --- | --- | --- | --- |
| OSPS-AC-04.01 | Parcial | Parcial | [CI](../../.github/workflows/ci.yml) hereda lectura y [publicación](../../.github/workflows/release.yml) parte de permisos vacíos. Falta verificar el valor por defecto para flujos sin declaración. |
| OSPS-BR-02.01 | Cumple | Cumple | [VERSION](../../VERSION), el [historial](../../CHANGELOG.md) y el [control de etiqueta](../../scripts/release.py) identifican cada entrega con una versión propia. |
| OSPS-BR-04.01 | Cumple | Cumple | El [historial](../../CHANGELOG.md) y las notas describen los [cambios de seguridad de 0.6.1](../releases/0.6.1.md) y la [migración de 0.7.0](../releases/0.7.0.md). |
| OSPS-BR-05.01 | Parcial | Parcial | [CI](../../.github/workflows/ci.yml) usa APT para Linux. Las descargas de [Blood y Tcl/Tk](../../desktop/toolchain.py) y de [Blood para macOS](../../scripts/macos.sh) tienen verificación propia. Falta justificar dónde no hay gestor estándar aplicable. |
| OSPS-BR-06.01 | No cumple | No cumple | El [script de promoción](../../scripts/release.py) genera `SHA256SUMS`. Falta una firma verificable que cubra los archivos publicados o su manifiesto de huellas. |
| OSPS-DO-06.01 | Parcial | Cumple | [Distribución](../distribution.md#dependencias) explica selección, descarga y seguimiento de dependencias junto a los [pines revisados](../../scripts/agent_supply.py). |
| OSPS-DO-07.01 | Cumple | Cumple | [Compilación por plataforma](../../CONTRIBUTING.md#compilar-y-probar) con herramientas, bibliotecas, SDK y comandos. |
| OSPS-GV-01.01 | No cumple | Cumple | La [lista de responsables](../../MAINTAINERS.md) identifica por cuenta los accesos sensibles declarados. |
| OSPS-GV-01.02 | No cumple | Cumple | [Gobernanza](../../GOVERNANCE.md) y [responsables](../../MAINTAINERS.md) asignan las decisiones, la revisión y la publicación. |
| OSPS-GV-03.02 | Cumple | Cumple | La [guía de contribución](../../CONTRIBUTING.md) establece criterios de aceptación, pruebas y requisitos de revisión. |
| OSPS-LE-01.01 | Parcial | Parcial | La [declaración de derechos al contribuir](../../CONTRIBUTING.md#permiso-para-contribuir) no acredita una comprobación exigida por el sistema en cada commit. |
| OSPS-QA-03.01 | No cumple | No cumple | Existe [CI](../../.github/workflows/ci.yml). Falta acreditar que en `main` solo se admitan controles aprobados o excepciones manuales explícitas. |
| OSPS-QA-06.01 | Parcial | Parcial | Hay [pruebas en los PR de código](../../.github/workflows/ci.yml). Falta garantizar una batería automática previa a cada cambio aceptado en la rama principal. |
| OSPS-SA-01.01 | Parcial | Cumple | Los [manuales de uso](../../README.md) identifican a quien edita y sus agentes. La [arquitectura](../architecture.md) añade las responsabilidades e interacciones de núcleo, interfaces y servicios. |
| OSPS-SA-02.01 | Parcial | Cumple | Al [protocolo MCP](../security-harness.md) se suma el [inventario de interfaces externas](../architecture.md#qué-entra-y-sale-del-editor) con procesos, datos, destinos y archivos. |
| OSPS-SA-03.01 | Parcial | Cumple | El [análisis de amenazas](../threat-model.md) evalúa problemas probables de alto impacto y límites de los [controles](../../SECURITY.md). |
| OSPS-VM-01.01 | Parcial | Cumple | [Seguridad](../../SECURITY.md) fija plazos de respuesta y de divulgación coordinada. |
| OSPS-VM-03.01 | Cumple | Cumple | El [correo de seguridad](../../SECURITY.md) permite comunicar un hallazgo de forma privada directamente al proyecto. |
| OSPS-VM-04.01 | No cumple | Parcial | [Seguridad](../../SECURITY.md) define el canal de avisos. Falta evidencia de publicación con versiones afectadas y mitigación cuando haya un caso confirmado. |

## Nivel 3

| Control | Antes | Con guías | Evidencia y brecha |
| --- | --- | --- | --- |
| OSPS-AC-04.02 | Cumple | Cumple | [CI](../../.github/workflows/ci.yml) solo lee contenido. El [trabajo de publicación](../../.github/workflows/release.yml) consulta PR y artefactos y puede escribir la versión. |
| OSPS-BR-01.04 | Cumple | Cumple | La [publicación](../../scripts/release.py) comprueba formato y destino de la etiqueta, los padres y el árbol del cambio. Los flujos carecen de entradas manuales. |
| OSPS-BR-02.02 | Cumple | Cumple | La [promoción](../../scripts/release.py) exige nombres con versión y plataforma, y relaciona cada paquete con su huella en el manifiesto de la misma entrega. |
| OSPS-BR-07.02 | No cumple | Cumple | La [política de credenciales](../../GOVERNANCE.md) regula almacenamiento, acceso, rotación y revocación. |
| OSPS-DO-03.01 | Parcial | Parcial | La [guía de descarga](../../README.md#descargas) indica comparar las sumas. Falta explicar cómo verificar la autenticidad de cada archivo. |
| OSPS-DO-03.02 | No cumple | No cumple | [Distribución](../distribution.md) describe la publicación. Falta un procedimiento para que quien descarga compruebe la identidad del emisor. |
| OSPS-DO-04.01 | No cumple | Cumple | [Distribución](../distribution.md#soporte) delimita el alcance y la duración del soporte por plataforma. |
| OSPS-DO-05.01 | No cumple | Cumple | [Seguridad](../../SECURITY.md) y [distribución](../distribution.md#soporte) indican cuándo cesan las correcciones de seguridad. |
| OSPS-GV-04.01 | No cumple | Cumple | [Gobernanza](../../GOVERNANCE.md#acceso-a-recursos-sensibles) exige evaluar al colaborador antes de ampliar permisos sensibles. |
| OSPS-QA-02.02 | No cumple | No cumple | Los [avisos de terceros](../../THIRD_PARTY_NOTICES.md) enumeran componentes. Falta entregar un inventario de software (SBOM) para cada paquete compilado. |
| OSPS-QA-04.02 | No aplica | No aplica | Los [paquetes](../distribution.md) no integran subproyectos propios alojados en repositorios distintos. |
| OSPS-QA-06.02 | Parcial | Cumple | La [guía de contribución](../../CONTRIBUTING.md#pruebas-e-integración-continua) indica cuándo ejecutar pruebas locales y de CI y qué comandos usar en cada plataforma. |
| OSPS-QA-06.03 | Parcial | Cumple | Además de la [casilla de cobertura](../../.github/PULL_REQUEST_TEMPLATE.md), la [política de pruebas](../../CONTRIBUTING.md#pruebas-e-integración-continua) exige añadir o actualizar pruebas automáticas con los cambios relevantes. |
| OSPS-QA-07.01 | No cumple | No cumple | [Revisión](../../GOVERNANCE.md). Falta exigir en GitHub la aprobación de otra persona. Con una sola cuenta responsable, sus propios PR quedarían bloqueados. |
| OSPS-SA-03.02 | Parcial | Cumple | El [modelo de amenazas](../threat-model.md) relaciona la [superficie de ataque](../architecture.md) y las rutas críticas con los [controles existentes](../../SECURITY.md) y el riesgo residual. |
| OSPS-VM-04.02 | No cumple | No cumple | Faltan informes VEX que justifiquen por qué una vulnerabilidad de un [componente](../../THIRD_PARTY_NOTICES.md) no afecta al editor cuando corresponda. |
| OSPS-VM-05.01 | No cumple | No cumple | La [revisión de dependencias](../../CONTRIBUTING.md) carece de umbrales para corregir vulnerabilidades e incompatibilidades de licencia detectadas por análisis de componentes (SCA). |
| OSPS-VM-05.02 | No cumple | No cumple | Falta una política que exija resolver incumplimientos del análisis de componentes antes de [publicar](../distribution.md). |
| OSPS-VM-05.03 | No cumple | No cumple | El [control de pines](../../scripts/agent_supply.py) no detecta automáticamente dependencias maliciosas ni vulnerabilidades conocidas. Faltan bloqueo y gestión de excepciones justificadas. |
| OSPS-VM-06.01 | No cumple | No cumple | Los [criterios de revisión](../../CONTRIBUTING.md) carecen de umbrales de corrección para hallazgos del análisis estático de seguridad (SAST). |
| OSPS-VM-06.02 | No cumple | No cumple | Falta que el [CI](../../.github/workflows/ci.yml) analice todos los cambios con esa política y bloquee incumplimientos, salvo excepciones justificadas por falta de exposición. |
