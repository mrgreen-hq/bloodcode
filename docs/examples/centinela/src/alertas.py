from collections import Counter

from src.modelo import Alerta


def prioridad(nivel: int) -> str:
    """Agrupa un nivel de Wazuh según los umbrales de BloodCode."""
    if not 0 <= nivel <= 15:
        raise ValueError("Nivel fuera del intervalo 0–15")
    if nivel >= 12:
        return "Crítica"
    if nivel >= 8:
        return "Alta"
    if nivel >= 4:
        return "Media"
    return "Baja"


def resumir(alertas: list[Alerta]) -> str:
    totales = Counter(prioridad(a.nivel) for a in alertas)
    partes = [f"Total {len(alertas)}"]
    for nombre in ("Crítica", "Alta", "Media", "Baja"):
        partes.append(f"{nombre} {totales[nombre]}")
    return " · ".join(partes)


def urgentes(alertas: list[Alerta]) -> list[Alerta]:
    return [a for a in alertas if prioridad(a.nivel) == "Crítica"]
