# Trabajar en BloodCode

Empieza por [CONTRIBUTING.md](CONTRIBUTING.md) para elegir pruebas, revisar el estilo y declarar la asistencia de IA. Comprueba la rama y el diff antes de editar. Conserva el trabajo ajeno.

- `src/` reúne el núcleo Blood y la interfaz AppKit. [desktop/build.py](desktop/build.py) enumera los siete módulos compartidos en `SHARED`. Mantén el núcleo libre de vistas y conexiones. El acceso a archivos corresponde a `disk` y el intercambio por stdio a `cyber_mcp`.
- `desktop/native/` contiene los adaptadores Blood, el puente C y las vistas Tcl/Tk. Delega la lógica en Blood. Usa `snake_case` en Blood y Python y conserva los espacios de nombres de Tcl. Consulta las [capas y sus límites](docs/architecture.md).
- `scripts/` verifica el repositorio y prepara entregas. `docs/` reúne manuales y notas. Mantén código, pruebas y explicación en el mismo PR.

| Cambio | Comprobación local mínima desde la raíz |
| --- | --- |
| Todos, incluidos manuales | `python3 scripts/check.py` y `git diff --check` |
| Scripts, CI o empaquetado | `python3 -B -m unittest discover -s scripts`, `python3 -B -m unittest discover -s desktop` y `python3 -B scripts/security.py --profile policy` |
| AppKit o núcleo | `scripts/macos.sh` en macOS |
| Tcl/Tk, puente o núcleo | `python3 -B desktop/build.py --test` y pruebas de vistas y paquete de [Windows y Linux](CONTRIBUTING.md#windows-y-linux) |

Usa datos sintéticos, transportes simulados y ejecutables de prueba. Indica los sistemas que no pudiste comprobar. Este repositorio de código disponible es público. Excluye claves, rutas personales, registros y datos privados. Para una vulnerabilidad sigue [SECURITY.md](SECURITY.md). Deja publicaciones, etiquetas y cambios de acceso a los [responsables](MAINTAINERS.md).
