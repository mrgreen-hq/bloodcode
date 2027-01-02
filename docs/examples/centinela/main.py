from pathlib import Path

from src.informe import informe
from src.lectura import leer


if __name__ == "__main__":
    ruta = Path(__file__).parent / "datos" / "eventos.json"
    print(informe(leer(ruta)))
