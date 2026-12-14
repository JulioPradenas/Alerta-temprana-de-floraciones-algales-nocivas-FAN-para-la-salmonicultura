# ADR-04 — Backtest as-of con timestamps de disponibilidad

**Estado:** Aceptada · **Fecha:** 2026-12-14

## Contexto

Es el error más común y más destructivo en este tipo de proyecto: simular "qué habría dicho el sistema el 1 de abril de 2021" usando datos que en esa fecha **no existían**. Un reanálisis de 2026 contiene información de abril de 2021; usarlo para "predecir" abril de 2021 es leakage puro y produce resultados espectaculares y falsos.

## Decisión

Toda predicción simulada en la fecha *t* usa **solo** datos cuyo timestamp de disponibilidad sea ≤ *t*. Se modela la latencia real de cada fuente:

| Fuente | Latencia simulada |
|---|---|
| MY diario 4 km | ~8 días |
| MY 300 m mensual | ~2 meses |
| ERA5T | ~5 días |
| NRT | ~1 día |

Implementación: cada registro del data lake lleva `available_at`, distinto de `valid_time`. El backtest filtra por `available_at`, nunca por `valid_time`.

## Consecuencias

- Los resultados serán **peores** que un backtest ingenuo. Eso es la señal de que está bien hecho.
- El test de leakage es obligatorio en CI: cualquier intento de leer datos con `available_at > t` debe fallar.
- La latencia de MY (~8 días) es una restricción dura del backtest histórico; el NRT no puede validar 2016 ni 2021 porque empieza en 2023-10.
- El modo sombra es, en el fondo, el único backtest sin supuestos de latencia: por eso existe.
