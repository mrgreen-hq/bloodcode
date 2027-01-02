from dataclasses import dataclass


@dataclass(frozen=True)
class Alerta:
    nivel: int
    descripcion: str
