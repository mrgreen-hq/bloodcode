# Modelo de amenazas de BloodCode

El editor trabaja con los permisos de la cuenta que lo inicia. Los activos principales son el código y los cambios sin guardar, las credenciales y cuotas de los proveedores, los datos de incidentes y la integridad de los paquetes que ejecuta cada persona. La [arquitectura](architecture.md) identifica las entradas, procesos, archivos y destinos que intervienen.

## Límites de confianza

1. **Del proyecto al editor.** Los nombres de archivo, el texto, los enlaces y las alertas son datos potencialmente hostiles. Otro proceso puede cambiar la carpeta mientras está abierta.
2. **De la ventana al proveedor.** Una consulta puede salir del equipo. Una CLI es un programa independiente con acceso a la cuenta local. Un intermediario en la misma máquina puede reenviar solicitudes.
3. **Del cliente MCP al servidor de Cyber.** El cliente inicia el proceso y elige los datos. El servidor valida las entradas. El cliente decide qué guarda o comparte de los resultados.
4. **Del repositorio al equipo.** Contribuyentes, proveedores de dependencias, infraestructura de CI y responsables de publicación intervienen en los archivos que recibe quien instala el editor.

## Escenarios de mayor impacto

Prioriza los casos que pueden exponer información o modificar código con una acción habitual, como abrir una carpeta, aprobar una tarea o instalar una versión. Un cambio en la distribución también puede afectar a varias instalaciones a la vez.

| Escenario y daño posible | Controles actuales | Riesgo que queda |
| --- | --- | --- |
| Un tercero sustituye un archivo antes de guardar. Se pierde trabajo o se modifica otro documento. | [Disco](../src/disk.blood) comprueba tipo, tamaño y enlaces. Al guardar sobre el original, [macOS](../src/model.blood) pide confirmar un cambio externo y [Tk](../desktop/native/files.blood) rechaza el conflicto. | La comprobación y la escritura ocurren en momentos distintos. Evita directorios que terceros puedan reemplazar. |
| Un nombre o una respuesta llega al intérprete como código. Podría ejecutar acciones con los permisos de la cuenta. | El [puente de Tk](../desktop/native/bridge.c) pasa los datos en variables separadas del script. Los adaptadores de CLI pasan argumentos directamente al proceso. | Una vista nueva que evalúe datos como instrucciones o una CLI que los reinterprete puede perder esa separación. |
| Una selección, un borrador o una respuesta revela secretos a otro proveedor. Una ruta errónea recibe la clave o genera consumo. | El [detector local](../src/agent_safety.blood) examina texto y nombres. Se confirma el envío. La [API directa](../src/transport.blood) restringe las URL y desactiva las redirecciones. [macOS](../src/api_agent.blood) revisa el mensaje después de cada lectura autorizada. | Los patrones pueden omitir datos sensibles. La ruta en foco, los cambios sin guardar y las [respuestas de fases anteriores](../src/flow.blood) pueden revelar información al compartirlos. |
| Una instrucción en el proyecto induce a una CLI o a un servidor externo a leer datos privados o editar fuera del alcance previsto. | Los adaptadores de [macOS](../src/providers.blood) y [Tk](../desktop/native/agents.blood) distinguen revisión y edición. El [registro MCP](../src/registry.blood) valida las entradas y comprueba cambios antes de guardar. | Los permisos efectivos dependen del ejecutable y de su configuración. El texto de los argumentos, el entorno y los archivos temporales pueden ser visibles para otros procesos autorizados. Cancelar una tarea no revierte sus efectos. |
| Un lote de alertas o un mensaje MCP manipulado distorsiona la clasificación, expone datos del incidente o agota recursos. | [Cyber](../src/cyber_tools.blood) limita tamaño, profundidad y registros, rechaza claves duplicadas y resume por gravedad. [MCP](../src/cyber_mcp.blood) acota cada mensaje y valida la sesión y los argumentos. | Los recuentos dependen de los datos recibidos. El cliente ya conoce los originales. El texto añadido a mano y la referencia del caso pueden salir del equipo si se envía la tarea. |
| Un cambio en las herramientas, el CI o el paquete introduce un ejecutable o una biblioteca alterados. | [agent_supply.py](../scripts/agent_supply.py) coteja versiones, huellas y acciones. [security.py](../scripts/security.py) comprueba el paquete según la plataforma. La [publicación](../scripts/release.py) contrasta el árbol probado y los artefactos del PR. | Una suma obtenida del mismo origen que el paquete no basta si ese origen está comprometido. También hay que proteger las bibliotecas instaladas y revisar los cambios de herramientas y de permisos. |

## Cuándo revisarlo

Si un PR cambia una ruta de datos, un permiso, el formato de entrada o la entrega, identifica el activo afectado, actualiza el escenario correspondiente y añade una prueba con datos ficticios. Consulta las [pruebas de Cyber y de los paquetes](security-harness.md#verificar-una-compilación). Comunica cualquier posible vulnerabilidad por el [canal privado](../SECURITY.md).
