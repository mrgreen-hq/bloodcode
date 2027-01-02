import json
from pathlib import Path

from src.modelo import Alerta


def leer(ruta: Path) -> list[Alerta]:
    eventos = json.loads(ruta.read_text(encoding="utf-8"))
    return [Alerta(e["rule"]["level"], e["description"]) for e in eventos]
