"""Índice de riesgo explicable de floraciones algales nocivas (FAN).

Este paquete implementa un piloto abierto de vigilancia satelital descrito en
``PLAN.md``. La regla de diseño central es la honestidad sobre los límites:
el producto es *semanal* porque la resolución de 300 m es mensual, y el índice
*alerta sobre riesgo* en lugar de estimar pérdidas.
"""

__version__ = "1.1.0"

__all__ = ["__version__"]
