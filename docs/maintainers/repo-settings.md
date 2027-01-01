# Ajustes del repositorio pendientes de aprobación

Estas propuestas se refieren solo a [mrgreen-hq/bloodcode](https://github.com/mrgreen-hq/bloodcode). La edición de este documento no modifica la configuración. Cada fila requiere una decisión de administración. Antes de activar una regla anota su estado anterior y comprueba si la organización ya impone otra más estricta.

## Ramas, etiquetas y entregas

| Ruta desde Settings | Propuesta y control | Consecuencia y comprobación |
| --- | --- | --- |
| Rules → Rulesets → New branch ruleset | Seleccionar `main`, **Active**, sin excepciones. Activar **Require a pull request before merging** con cero aprobaciones obligatorias, **Restrict deletions**, **Block force pushes** y **Require status checks to pass**. Exigir solo `verify` de GitHub Actions. Conservar los commits de fusión. OSPS-AC-03.01, AC-03.02 y QA-03.01. | Esperar primero un resultado de [CI](../../.github/workflows/ci.yml) con ese nombre. Probar un PR de documentación y uno de código. Exigir los trabajos por plataforma bloquearía o confundiría casos sin compilación. Se propone dejar desmarcada la actualización obligatoria de cada rama para evitar ejecuciones en cadena. Para publicar sigue siendo necesario que coincidan los árboles. |
| Rules → Rulesets → New tag ruleset | Para `v*`, **Active**, **Restrict creations**. Reservar la excepción de creación a la función de publicación mediante un equipo autorizado o, mientras haya una sola persona administradora, **Repository admin**. OSPS-BR-01.03. | Sin excepción nadie podría emitir una versión. Revisar la lista efectiva antes de activarlo. La excepción por rol incluye a toda futura cuenta administradora. |
| Rules → Rulesets → New tag ruleset | En otra regla activa para `v*`, sin excepciones, activar **Restrict updates**, **Restrict deletions** y **Block force pushes**. OSPS-BR-02.01 y BR-02.02. | La excepción para crear etiquetas no permite moverlas. Un error exige otra versión. Consultar las reglas efectivas antes de una entrega autorizada. |
| General → Releases → Enable release immutability | Bloquear las etiquetas y los archivos de las versiones que se publiquen a partir de la activación. OSPS-BR-06.01 y DO-03.01. | Completar y revisar el borrador antes de publicar. Una corrección de archivos requiere otra versión. Las antiguas siguen sin esta garantía. Verificar el distintivo **Immutable** y ejecutar la [comprobación de descargas](../distribution.md#comprobar-una-descarga). |
| General → Pull Requests → Automatically delete head branches | Eliminar las ramas de origen al integrar, salvo ramas protegidas. Higiene del repositorio. | Puede afectar a PR encadenados. Conservar las referencias al PR, commit y ejecución para verificar la promoción. Comprobar que la rama ya no se usa antes de fusionar. |

**Una aprobación obligatoria de otra persona bloquearía los PR propios de quien hoy mantiene el proyecto.** El mismo problema afecta a la revisión obligatoria de CODEOWNERS. La propuesta inicial deja OSPS-QA-07.01 pendiente hasta contar con otra persona autorizada. Un borrador omite los trabajos. Comprobar siempre la ejecución de la revisión lista antes de integrar.

## Seguridad y comunidad

En las filas de seguridad, **Advanced Security** está en Settings → Security and quality. Verificar cada activación en la misma pantalla y comprobar quién recibe las alertas.

| Ruta desde Settings | Propuesta y control | Consecuencia y comprobación |
| --- | --- | --- |
| Advanced Security → Private vulnerability reporting → Enable | Recibir informes privados por GitHub. OSPS-VM-03.01. | Aparece **Report a vulnerability** en Security → Advisories. Hay que atender ese buzón además del [correo actual](../../SECURITY.md). |
| Advanced Security → Secret Protection → Secret scanning → Enable | Analizar el historial y las contribuciones. OSPS-BR-07.01. | Puede detectar credenciales antiguas o falsos positivos. Revisar las alertas en privado y revocar cualquier credencial expuesta. |
| Advanced Security → Secret Protection → Push protection → Enable | Bloquear envíos con patrones reconocidos. OSPS-BR-07.01. | Puede detener ejemplos de prueba. Sustituirlos por datos sintéticos y revisar las excepciones. No detecta todos los secretos. |
| Advanced Security → Dependency graph → Enable y Dependabot alerts → Enable | Habilitar primero el grafo y luego los avisos. Apoya OSPS-VM-05.03. | Revisar dependencias detectadas y destinatarios. El grafo no sustituye la revisión de Blood, Tcl/Tk ni zlib. |
| Advanced Security → Dependabot security updates → Enable | Permitir PR de corrección de dependencias vulnerables donde haya soporte. Apoya OSPS-VM-05.02. | Pueden generar ejecuciones de CI adicionales. Contrastar los SHA antes de actualizar los pines. Es independiente de la [revisión semanal de versiones](../../.github/dependabot.yml). |
| Advanced Security → Code scanning → Tools → CodeQL analysis → Set up → Default | Revisar que incluya Python, C/C++ para el puente y GitHub Actions para los workflows. Confirmar con **Enable CodeQL**. Apoya OSPS-VM-06.02. | No analiza Blood ni Tcl. Validar los lenguajes y el primer análisis en Security. Activa análisis automáticos, incluidos los periódicos de la configuración predeterminada, con consumo de Actions. No impone por sí solo un umbral de bloqueo. |
| General → Features → Discussions | Habilitar preguntas y debate público. OSPS-GV-02.01. | Requiere moderación y una indicación visible del canal privado de seguridad. Evitar publicar informes sensibles. |
| General → Features → Wikis | Desactivar tras comprobar que toda guía útil está en el repositorio. OSPS-DO-01.01. | El contenido de la wiki dejará de ser accesible por esa vía. Migrar primero las páginas y corregir enlaces. |

## Qué ya define el código

- [Dependabot](../../.github/dependabot.yml) agrupa semanalmente las propuestas de versión de Actions. Al revisar un PR, comprueba el repositorio de origen, la versión y el commit completo contra la publicación. Actualiza también [agent_supply.py](../../scripts/agent_supply.py) y sus pruebas. Los cambios de compilador y bibliotecas requieren seguimiento manual.
- [Scorecard](../../.github/workflows/scorecard.yml) solicita publicar los resultados en OpenSSF con cada envío a `main`. Usa OIDC en el trabajo de análisis y no sube SARIF. Revisa el resumen del trabajo y [el resultado público](https://api.scorecard.dev/projects/github.com/mrgreen-hq/bloodcode) para el commit esperado. Un fallo transitorio de red puede producir solo un aviso.
- La [publicación](../../.github/workflows/release.yml) empieza con una etiqueta. Antes de autorizar una, revisa las reglas sobre `v*` y quién puede crear esas referencias. El propio workflow procede de la referencia etiquetada.

Referencias de GitHub sobre [reglas de ramas y etiquetas](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository), [protecciones del repositorio](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-security-and-analysis-settings-for-your-repository), [CodeQL](https://docs.github.com/en/code-security/how-tos/find-and-fix-code-vulnerabilities/configure-code-scanning/configure-code-scanning) y [versiones inmutables](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/establish-provenance-and-integrity/prevent-release-changes).

## Evidencia para OSPS Baseline

Al revisar la [versión 2026.08.28](https://baseline.openssf.org/versions/2026-08-28), distingue las instrucciones de una entrega comprobada.

| Control | Estado que aporta este cambio | Evidencia y límite |
| --- | --- | --- |
| OSPS-DO-03.01 | Cumple | [Integridad y autenticidad de las descargas](../distribution.md#comprobar-una-descarga), con los límites de 0.7.0. |
| OSPS-DO-03.02 | Cumple | [Identidad del flujo emisor](../distribution.md#verificar-el-emisor-y-los-archivos) con repositorio, workflow y referencia. |
| OSPS-BR-06.01 | Parcial | La [promoción](../../scripts/release.py) exige la atestación. Falta comprobarla sobre una versión publicada. |
| OSPS-QA-02.02 | Parcial | Hay [generador y pruebas](../../scripts/test_sbom.py). Falta comprobar los tres inventarios en una entrega. |

Un trabajo `verify` correcto no acredita por sí solo que GitHub lo exija. Comprueba la regla efectiva de `main` antes de contar OSPS-QA-03.01.
