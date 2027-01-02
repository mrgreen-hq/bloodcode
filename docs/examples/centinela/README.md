# Centinela

Proyecto de práctica para [BloodCode](../../../README.md#prueba-con-una-función). Abre `centinela` como carpeta del editor. Sigue la función [prioridad](src/alertas.py) hasta [el informe](src/informe.py) y compara los resultados con [las pruebas](tests/test_prioridad.py).

Para ejecutar el ejemplo, usa Python 3.9 o posterior en una terminal dentro de esta carpeta. Solo necesitas la biblioteca estándar.

```sh
python3 -B main.py
python3 -B -m unittest discover -s tests -v
```

En Windows puedes sustituir `python3` por `py -3`. El primer comando muestra este informe y el segundo ejecuta tres pruebas.

```text
Total 2 · Crítica 1 · Alta 0 · Media 1 · Baja 0
Revisar · Primer evento de prueba
```

El lector espera la estructura de los [dos eventos ficticios](datos/eventos.json). Para repetir el recuento en [MrGreen Cyber](../../security-harness.md#prueba-de-un-minuto), selecciona el JSON completo. Solo la primera línea del informe corresponde al resumen de Cyber. La segunda la genera el ejemplo en Python.
