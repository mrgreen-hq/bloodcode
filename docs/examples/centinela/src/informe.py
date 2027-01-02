from src.alertas import resumir, urgentes
from src.modelo import Alerta


def informe(alertas: list[Alerta]) -> str:
    lineas = [resumir(alertas)]
    for alerta in urgentes(alertas):
        lineas.append(f"Revisar · {alerta.descripcion}")
    return "\n".join(lineas)
