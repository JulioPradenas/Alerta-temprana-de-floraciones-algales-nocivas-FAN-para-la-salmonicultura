# Portafolio — bullets verificables (S8, E8.5)

## 3 bullets para CV / LinkedIn

- **Backtest as-of y resultado negativo:** ejecuté un backtest as-of de un índice de anomalías de clorofila sobre **12.012 sitio-semanas** (21 centros, 2016–2026) y **3 eventos FAN**; resultado: **0/3 eventos con alerta en 7–14 días** y carga de alertas fuera de eventos de **91/8.388 (1,08 %)**. Documenté el no-go y reencuadré el producto como monitor semanal/nowcast en lugar de alerta temprana.
- **Monitor semanal reproducible:** construí un monitor de **21 centros C4** con CHL 4 km, ERA5 y física, latencias explícitas, estados descriptivos y dashboard estático; el último corte mostró **7 centros con anomalía moderada, 11 sin anomalía y 3 sin dato**. El boletín y el dashboard se regeneran con `scripts/update_monitor_weekly.py` y se validan contra el hash SHA-256 del protocolo.
- **Catálogo y extracción con trazabilidad:** armé un catálogo de **3 eventos** a partir de **33 fragmentos de 10 fuentes primarias**, con esquema Pydantic y cita textual por campo; evalué un extractor LLM con un golden set de **20 fragmentos** y obtuve **F1 = 1,00** en taxón, fechas, región y toneladas, con **0 campos sin respaldo**.

## Versión corta para LinkedIn

> Construí un monitor semanal de FAN con datos satelitales abiertos para 21 centros de salmonicultura en Los Lagos y Magallanes. El backtest as-of de mi hipótesis de alerta temprana dio **0/3 eventos con alerta a 7–14 días**, así que documenté el resultado negativo y pivoté a un monitor/nowcast con límites y latencias explícitas. Incluye dashboard reproducible, catálogo de eventos con citas y extracción LLM evaluada. Repo: <https://github.com/JulioPradenas/fan-salmonicultura-chile>

## Evidencia

- `reports/backtest.md` — estudio de factibilidad y resultado negativo.
- `reports/dashboard/index.html` — dashboard v1.
- `reports/event_catalog.md` y `reports/llm_eval.md` — catálogo y evaluación LLM.
- `reports/informe_tecnico.md` — informe técnico v1.0.0.

*Los números corresponden a las corridas del 16-dic-2026 sobre los datos locales disponibles. No es una alerta oficial; la ausencia de anomalía no implica ausencia de riesgo.*
