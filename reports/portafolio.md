# Portafolio — bullets verificables (S8, E8.5)

## 3 bullets para CV / LinkedIn

- **Backtest as-of y resultado negativo:** ejecuté un backtest as-of de un índice de anomalías de clorofila sobre **12.012 sitio-semanas** (21 centros, 2016–2026) y **3 eventos FAN**; resultado: **0/3 eventos con alerta en 7–14 días** y carga de alertas fuera de eventos de **91/8.388 (1,08 %)**. Después pre-registré y ejecuté una evaluación ampliada a **156 sitios y 9 eventos de mortalidad**: **0/6 eventos nuevos con alerta** (0/9 con originales) y **0,32 %** de carga en el C4 ampliado. Documenté el no-go y reencuadré el producto como monitor semanal/nowcast en lugar de alerta temprana.
- **Monitor semanal reproducible:** construí un monitor de **21 centros C4** con CHL 4 km NRT (latencia medida **1,96 días**), ERA5 y física, latencias explícitas, estados descriptivos y dashboard estático; el corte 2026-12-14 mostró **7 centros con anomalía fuerte, 11 sin anomalía y 3 sin dato**. El boletín y el dashboard se regeneran con `scripts/update_monitor_weekly.py`, corren semanalmente en GitHub Actions y se publican en Pages; se validan contra el hash SHA-256 del protocolo.
- **Catálogo y extracción con trazabilidad:** armé un catálogo de **10 eventos revisados** a partir de **49 fragmentos de 16 fuentes primarias**, con esquema Pydantic y cita textual por campo; evalué un extractor LLM con un golden set de **20 fragmentos** y obtuve **F1 = 1,00** en taxón, fechas, región y toneladas, con **0 campos sin respaldo**.

## Versión corta para LinkedIn

> Construí un monitor semanal de FAN con datos satelitales abiertos para 21 centros de salmonicultura en Los Lagos y Magallanes. El backtest as-of de mi hipótesis de alerta temprana dio **0/3 eventos con alerta a 7–14 días**; una evaluación ampliada pre-registrada a 156 sitios dio **0/6 eventos nuevos**, así que documenté el resultado negativo y pivoté a un monitor/nowcast con límites y latencias explícitas. Incluye dashboard reproducible, capa NRT, catálogo de 10 eventos con citas y extracción LLM evaluada. Repo: <https://github.com/JulioPradenas/fan-salmonicultura-chile>

## Evidencia

- `reports/backtest.md` — estudio de factibilidad y resultado negativo.
- `reports/dashboard/index.html` — dashboard v1.
- `reports/event_catalog.md` y `reports/llm_eval.md` — catálogo y evaluación LLM.
- `reports/evaluacion_ampliada/resultados.md` — evaluación ampliada pre-registrada (0/6).
- `reports/v1.1_entrega.md` — cierre v1.1.0.
- `reports/informe_tecnico.md` — informe técnico v1.0.0 + adenda v1.1.0.

*Los números corresponden a las corridas del 16–17-dic-2026 sobre los datos locales disponibles. No es una alerta oficial; la ausencia de anomalía no implica ausencia de riesgo.*
