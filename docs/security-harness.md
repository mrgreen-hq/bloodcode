# MrGreen Cyber en BloodCode

MrGreen Cyber prepara tareas de ciberseguridad defensiva para el agente que elijas en el editor. El análisis de severidad y la creación del borrador funcionan sin conexión y sin clave. Un envío posterior al modelo sigue las [condiciones del proveedor](mrgreen.md).

## Prueba de un minuto

1. Abre una carpeta de pruebas y crea un documento JSON con estos dos eventos ficticios.

   ```json
   [
     {"rule":{"level":12},"description":"Primer evento de prueba"},
     {"rule":{"level":"5"},"description":"Segundo evento de prueba"}
   ]
   ```

2. Selecciona el JSON completo. En **Agentes** elige tu agente y abre **MrGreen Cyber…** con **⌥⌘U** en macOS o **Ctrl+Alt+U** en Windows y Linux.
3. Elige **Wazuh**, **Triaje** y la referencia opcional `INC-42`. En macOS activa **Resumir las alertas del JSON seleccionado**. En Windows o Linux activa **Resumir las alertas JSON seleccionadas en el editor**. Pulsa **Vista previa**.
4. Comprueba el resultado. El borrador debe incluir `Total 2 · Crítica 1 · Alta 0 · Media 1 · Baja 0`. Las descripciones se descartan. Sin selección puedes preparar una guía sin eventos.
5. Pulsa **Usar borrador** o cancela. Si ya tenías una tarea, revisa el reemplazo antes de aceptarlo. La edición y los adjuntos quedan desactivados. Comprueba el destino y el texto con **Revisión local** en Windows o Linux y **Revisión de seguridad…** en macOS. El agente solo se inicia cuando confirmas el envío.

En Windows y Linux, cambiar de plataforma, tarea, referencia u opción de resumen invalida la vista previa. Vuelve a generarla antes de aceptar. Para trabajar con adjuntos usa **Salir de Cyber**. En Windows y Linux el botón está junto a **Tarea** y conserva el borrador. En macOS está en el menú **Agentes** y vacía la tarea tras confirmar. Usa una carpeta aislada sin datos de producción si vas a trabajar con una CLI. El modo de solo texto restringe qué adjunta BloodCode. Cada CLI sigue teniendo los permisos de su proceso y puede cargar su configuración o leer archivos del proyecto.

## Qué puede analizar

| Plataforma | Identificador MCP | Un registro de ejemplo | Otras formas admitidas |
| --- | --- | --- | --- |
| Wazuh | `wazuh` | `{"rule":{"level":10}}` | Nivel entero o cadena decimal entre 0 y 15 |
| [Elastic Security](https://www.elastic.co/guide/en/security/8.19/alert-schema.html) | `elastic` | `{"kibana.alert.severity":"high"}` | También `kibana → alert → severity` o `signal → rule → severity` anidados |
| [Microsoft Sentinel](https://learn.microsoft.com/en-us/rest/api/securityinsights/incidents/list?view=rest-securityinsights-2025-09-01) | `sentinel` | `{"properties":{"severity":"Medium"}}` | También `severity` en la raíz del incidente |

La selección puede ser un objeto o una lista de 1 a 200 registros. Wazuh y Elastic también aceptan resultados en `hits.hits[]._source` y Sentinel admite `value[]`. El máximo es de 96 000 bytes UTF-8. Convierte NDJSON en una lista antes de seleccionarlo. Si hay claves duplicadas, valores contradictorios, registros sin severidad válida o patrones sensibles detectados se rechaza el lote completo.

La clasificación de Wazuh es una decisión de BloodCode. Los niveles 0–3, 4–7, 8–11 y 12–15 se agrupan como baja, media, alta y crítica. En las etiquetas de texto se aceptan `low`, `medium`, `high` y `critical` sin distinguir mayúsculas. `informational` se agrupa en baja. Se cuentan registros, incluidos duplicados. El total de incidentes exportados de Sentinel puede diferir del número de alertas subyacentes.

El resumen sirve para priorizar la revisión. Los recuentos por sí solos no permiten determinar una causa, ordenar acontecimientos ni verificar que una medida funcionó. Esta versión trabaja con exportaciones. No consulta cuentas de las plataformas ni cambia el estado de incidentes.

## Conectar un cliente de agentes por MCP

En **MrGreen Cyber** abre **Conectar MCP…** en macOS o **Conectar por MCP** en Windows y Linux. También puedes usar **MCP** en la cabecera del panel de agentes de Windows y Linux. Copia el JSON y combina la entrada `mrgreen-cyber` con los demás servidores de un cliente local de confianza que acepte `mcpServers`. Conserva las entradas existentes. Si mueves el editor, vuelve a copiar la configuración. El JSON contiene rutas locales. Evita publicarlo.

El cliente inicia el ejecutable de la aplicación con el único argumento `--cyber-mcp`. Al actualizar Windows o Linux desde 0.6.1, copia de nuevo la configuración para sustituir la invocación del JAR por la ruta de `BloodCode.exe` o `bloodcode`. El servidor intercambia JSON-RPC por [stdio](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) con un mensaje UTF-8 por línea y un máximo de 262 144 bytes antes del salto. No abre un puerto ni inicia el editor gráfico. Tras [inicializar la sesión](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle), el cliente puede descubrir [herramientas](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) y [prompts](https://modelcontextprotocol.io/specification/2025-11-25/server/prompts).

| Entrada | Función | Argumentos |
| --- | --- | --- |
| `bloodcode_alert_summary` | Devuelve solo recuentos por gravedad | `platform` y `alerts` obligatorios |
| `bloodcode_triage` | Priorizar la revisión y definir cuándo escalar | `platform`, opcionales `caseId` y `alerts` |
| `bloodcode_timeline` | Preparar una cronología verificable e identificar vacíos | Los mismos |
| `bloodcode_remediation` | Planear correcciones, pruebas y reversión | Los mismos |

Ejemplo de argumentos para `tools/call` con `name` igual a `bloodcode_alert_summary`. El valor de `alerts` es una cadena JSON.

```json
{"platform":"sentinel","alerts":"[{\"properties\":{\"severity\":\"High\"}}]"}
```

La referencia de caso admite hasta 40 caracteres ASCII. Comienza con letra o número y permite `-` y `_`. Usa un alias sin datos privados. El servidor local recibe los registros que le entregue el cliente. Su salida omite los campos originales. Un cliente externo podría conservar o transmitir las entradas según su propia configuración. Si los eventos deben permanecer fuera del cliente, genera el resumen en el editor y comparte únicamente los recuentos revisados.

## Habilidades para los agentes

Los tres paquetes incluyen `cyber/skills/`. En macOS se encuentra junto a la aplicación. En Windows y Linux está dentro de `BloodCode`. Revisa cada `SKILL.md` y añade solo las carpetas necesarias al directorio de habilidades de tu cliente. El editor ofrece las mismas tareas directamente. La instalación en clientes externos es opcional y manual.

- [Triaje](../desktop/cyber/skills/mrgreen-cyber-triage/SKILL.md) propone prioridades y criterios de escalado.
- [Cronología](../desktop/cyber/skills/mrgreen-cyber-timeline/SKILL.md) separa hechos verificados, hipótesis y datos ausentes.
- [Remediación](../desktop/cyber/skills/mrgreen-cyber-remediation/SKILL.md) pide comprobar cada medida y prever cómo revertirla.

## Verificar una compilación

Después de [compilar y probar](../CONTRIBUTING.md#compilar-y-probar), ejecuta desde la raíz del repositorio el perfil de tu plataforma con Python 3.9 o posterior. El perfil `policy` puede ejecutarse por separado, sin compilar.

```sh
python3 -B scripts/security.py --profile policy
python3 -B scripts/security.py --profile desktop
python3 -B scripts/security.py --profile macos
```

En Windows y Linux, extrae el paquete recién generado en `build/dist/` para que quede `build/dist/BloodCode/`. Si eliges otro directorio, conserva el nombre de la carpeta `BloodCode`. El perfil `desktop` compara el ejecutable con la compilación local en `build/desktop/`, verifica las habilidades contra el repositorio y comprueba la huella de las bibliotecas incluidas en Windows. Usa ese mismo ejecutable para comprobar la versión, iniciar MCP y abrir una ventana de prueba.

En Linux sin escritorio, si extraes el paquete en `$HOME/pruebas/`, usa un servidor gráfico virtual.

```sh
xvfb-run -a python3 -B scripts/security.py --profile desktop --package "$HOME/pruebas/BloodCode"
```

En Windows, si extraes el paquete en tu carpeta temporal, ejecuta la comprobación en PowerShell.

```powershell
python -B scripts/security.py --profile desktop --package "$env:TEMP\BloodCode"
```

`policy` contrasta orígenes, versiones, sumas y controles de los workflows. Los perfiles de plataforma incluyen esa verificación y una conversación MCP con los binarios locales usando alertas ficticias. El perfil opcional `all` requiere poder ejecutar ambas compilaciones en un mismo equipo. Estas pruebas no contactan con proveedores.

Para cada ejecución, `build/security/<id>/run.json` registra hora, alcance, resultado y huella de `steps.jsonl`. Los pasos identifican la política o el binario por SHA-256. Los resultados `FAILED` y `MISSING` terminan con un código de error. Los informes omiten mensajes y respuestas y quedan fuera de Git.
