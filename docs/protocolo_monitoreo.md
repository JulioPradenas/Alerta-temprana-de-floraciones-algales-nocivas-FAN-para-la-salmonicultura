# Protocolo del Monitor semanal FAN (pivote S4)

**Versión:** 1.1 · **Fecha:** 16-dic-2026 · **Estado:** vigente

> Sustituye al borrador de alerta temprana (`docs/protocolo_piloto.md`), que no se publica ni ejecuta tras el no-go de S4. El pivote está motivado en `reports/s4_decision.md`: el backtest as-of dio 0/3 eventos con alerta en 7–14 días.

## 1. Objetivo

Ofrecer un **barrido semanal de condiciones observadas** de clorofila y su contexto en los centros C4 de Los Lagos y Magallanes, con datos abiertos, latencias explícitas y límites visibles. El producto es un **nowcast/monitoreo**, no una alerta temprana ni un pronóstico.

No se estima pérdida esperada, no se clasifica especie ni toxicidad, no se identifica riesgo de empresas o centros.

## 2. Unidad, cadencia y cortes

- **Unidad:** centro C4 (21 sitios: casos y controles del catálogo C4). El catálogo maestro es `reports/spike/C4_sites.csv` y `dim_centro`/`dim_acs` como contexto.
- **Cadencia:** semanal; emisión los lunes.
- **Corte as-of:** cada emisión usa solo observaciones cuyo `valid_time + latencia ≤ week_start`.
- **Latencias del monitor:**
  - CHL 4 km NRT: **≤ 2 días** observados (1,96 en C3, medido 2026-12-14); alimenta el corte operativo cuando hay datos recientes.
  - CHL 4 km MY: **~8,96 días** observados; se conserva para el backtest histórico y como fallback si no hay NRT.
  - ERA5/ERA5T: **5 días** (ADR-04).
  - Física GLORYS: **60 días** (supuesto conservador; ADR-04 no lo fija).
- **CHL 300 m:** no entra al barrido semanal por su latencia ~2 meses; se usa como contexto retrospectivo en casos y estudio de factibilidad.

## 3. Variables y estados

- **Variable primaria:** `z_chl` = anomalía robusta de `log10(CHL 4 km + 0,1)` contra climatología de años anteriores (ventana ±15 d, mediana/MAD, piso 0,25), con ventana móvil de 7 días terminando en el corte. Sin imputación. El corte operativo usa NRT; la serie histórica de casos y el backtest de factibilidad usan MY.
- **Estados descriptivos del último corte** (no alerta operativa):
  - `sin_dato`: cobertura < 0,15 o `z_chl` ausente.
  - `sin_anomalia`: `z_chl < 1`.
  - `anomalia_moderada`: `1 ≤ z_chl < 2`.
  - `anomalia_fuerte`: `z ≥ 2` en una semana.
  - `anomalia_fuerte_sostenida`: `z ≥ 2` en dos semanas consecutivas (no se usa como alerta).
- **Contexto:** física 0–20 m (estratificación) y ERA5; se muestran solo si están disponibles. Los huecos se reportan como tales, no se rellenan.
- **Frescura:** cada salida muestra la última fecha de dato y el corte de ventana de cada fuente.

## 4. Producto y actualización

1. La ingesta operativa usa `scripts/ingest_nrt.py` (NRT 4 km diario) y `scripts/build_site_day_4km.py`; `scripts/build_nrt_live_monitor.py` construye el corte NRT y `scripts/build_monitor_dashboard.py` lo usa si está disponible.
2. `scripts/update_monitor_weekly.py` ejecuta el corte NRT (si existe), el build y las validaciones.
3. `scripts/build_monitor_dashboard.py` lee `data/processed/backtest_asof_site_week.parquet` y genera:
   - `reports/dashboard/index.html` (mapa, barrido de 21 centros, casos históricos, estudio de factibilidad);
   - `reports/monitor_weekly_manifest.json` (hashes, protocolo y fuente CHL);
   - `reports/monitor_semanal.md` (boletín semanal);
   - `data/processed/monitor_latest_site.parquet` (último corte por sitio).
4. El monitor describe **condiciones observadas con retraso**. No emite predicciones a 7–14 días ni constituye alerta oficial.
5. Los cambios de definición o de umbral generan una versión nueva del protocolo y un changelog; no se reescriben salidas pasadas.

## 5. Resultado de factibilidad y qué no se afirma

- El backtest as-of de la regla v0 está en `reports/backtest.md`: **0/3 eventos evaluables con alerta en la ventana de 7–14 días**. No se ajustaron umbrales tras ver el resultado.
- El monitor no afirma que la alerta temprana sea factible ni que exista un umbral validado. Un cambio de regla requeriría una **hipótesis nueva pre-registrada**, idealmente con más eventos y mejor resolución/latencia.
- No se imputan valores; `sin_dato` no es “sin riesgo”.

## 6. Criterios de calidad del monitor

- [ ] Reproducible desde datos locales; sin red para regenerar dashboard/boletín.
- [ ] 21 centros C4 cubiertos; mapa y tabla con estado, `z_chl`, cobertura y fechas de corte.
- [ ] Fechas de frescura y latencias visibles; ningún hueco rellenado.
- [ ] Disclaimer y límites en dashboard y boletín.
- [ ] Resultado negativo del backtest enlazado; sin etiquetas de alerta temprana en el producto.
- [ ] Cualquier nueva regla (v2) pre-registrada como hipótesis prospectiva separada.

## 7. Disclaimer

> Este es un ejercicio independiente de análisis de datos abiertos. **No es una alerta oficial ni reemplaza a IFOP, SERNAPESCA ni los programas de monitoreo de la industria.** El monitor es un nowcast semanal de condiciones observadas, con retrasos de datos y cobertura parcial; no es una alerta temprana validada. La ausencia de anomalía **no implica ausencia de riesgo**. No se identifica a empresas ni centros como “en riesgo”. Código abierto bajo licencia MIT; contenido bajo CC-BY-4.0.

## 8. Changelog

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0 | 16-dic-2026 | Pivote desde el borrador de alerta temprana: monitor semanal y estudio de factibilidad con resultado negativo. |
| 1.1 | 16-dic-2026 | Capa operativa con CHL 4 km NRT (latencia observada 1,96 d) y MY para backtest/fallback; hash del protocolo y manifiesto de ejecución. |
