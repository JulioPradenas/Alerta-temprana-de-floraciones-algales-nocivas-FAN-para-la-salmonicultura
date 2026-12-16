# Monitor semanal FAN — emisión 2026-12-14

**Tipo:** monitoreo / nowcast semanal de condiciones observadas. **No es alerta temprana validada.** El estudio de factibilidad S4 encontró 0/3 eventos evaluables con alerta en 7–14 días; ver [reports/backtest.md](backtest.md).

**Protocolo:** [docs/protocolo_monitoreo.md](../docs/protocolo_monitoreo.md) · **SHA-256:** `bd6dae2793a320e6e3298ae44f667eadf850781d52b6a487fd76f49024d05292` · **Generado:** 2026-12-16 17:22 UTC.

**Corte:** 2026-12-14 · **CHL 4 km hasta:** 2026-12-06 · **ERA5 hasta:** 2026-10-31 · **Física:** último dato 2026-10-31, latencia supuesta 60 días.

## Resumen

- 21 centros C4 monitorizados.
- 7 sitios con anomalía moderada o mayor; 11 sin anomalía; 3 sin dato.
- Las categorías son descriptivas; no son una alerta ni un pronóstico. Los huecos no se imputan.

## Búsqueda semanal — último corte

| Centro | Evento | Rol | ACS | Estado CHL | z CHL | Cobertura | Semanas z≥2 |
|---|---|---|---|---|---:|---:|---:|
| 120155 | magallanes_2026 | caso | 43B | Anomalía moderada | 1.53 | 33% | 0 |
| 120172 | magallanes_2026 | caso | 43B | Anomalía moderada | 1.53 | 33% | 0 |
| 120151 | magallanes_2026 | caso | 43B | Anomalía moderada | 1.36 | 50% | 0 |
| 120153 | magallanes_2026 | caso | 43A | Anomalía moderada | 1.27 | 56% | 0 |
| 120171 | magallanes_2026 | caso | 43B | Anomalía moderada | 1.26 | 33% | 0 |
| 120173 | magallanes_2026 | caso | 43A | Anomalía moderada | 1.25 | 33% | 0 |
| 120181 | magallanes_2026 | caso | 43A | Anomalía moderada | 1.23 | 67% | 0 |
| 120008 | magallanes_2026 | control | 44 | Sin anomalía | 0.82 | 17% | 0 |
| 120054 | magallanes_2026 | control | 44 | Sin anomalía | 0.82 | 17% | 0 |
| 103312 | comau_2021 | control | 16 | Sin anomalía | 0.38 | 50% | 0 |
| 102077 | comau_2021 | caso | 17A | Sin anomalía | 0.37 | 25% | 0 |
| 101293 | comau_2021 | caso | 17A | Sin anomalía | 0.34 | 33% | 0 |
| 102013 | comau_2021 | caso | 17A | Sin anomalía | 0.31 | 33% | 0 |
| 104187 | comau_2021 | control | 16 | Sin anomalía | 0.04 | 50% | 0 |
| 100206 | reloncavi_2016 | control | 3A | Sin anomalía | 0.02 | 33% | 0 |
| 102262 | reloncavi_2016 | caso | 2 | Sin anomalía | -0.12 | 50% | 0 |
| 100124 | reloncavi_2016 | caso | 2 | Sin anomalía | -0.12 | 25% | 0 |
| 103966 | reloncavi_2016 | caso | 2 | Sin anomalía | -0.13 | 100% | 0 |
| 100194 | reloncavi_2016 | control | 3A | Sin dato | — | 0% | 0 |
| 102082 | comau_2021 | caso | 17A | Sin dato | — | 0% | 0 |
| 102083 | comau_2021 | caso | 17A | Sin dato | — | 0% | 0 |

## Lectura

Sitios con anomalía moderada o mayor: 120155 (magallanes_2026, caso, z=1.53); 120172 (magallanes_2026, caso, z=1.53); 120151 (magallanes_2026, caso, z=1.36); 120153 (magallanes_2026, caso, z=1.27); 120171 (magallanes_2026, caso, z=1.26); 120173 (magallanes_2026, caso, z=1.25); 120181 (magallanes_2026, caso, z=1.23). Las categorías son descriptivas y no constituyen una alerta temprana validada; el backtest as-of no cumplió el criterio de 7–14 días. El dashboard está en [reports/dashboard/index.html](dashboard/index.html).

## Metodología

El monitor usa la anomalía robusta semanal de CHL 4 km (`z_chl`) del último corte as-of disponible y reporta la frescura de CHL, ERA5 y física. No imputa huecos ni emite predicciones a 7–14 días. Los estados (`sin_dato`, `sin_anomalia`, `anomalia_moderada`, `anomalia_fuerte`, `anomalia_fuerte_sostenida`) son descriptivos; no son una alerta operacional. La emisión se genera con el protocolo hasheado arriba y se regenera con `scripts/update_monitor_weekly.py`.

## Límites

- 4 km diario no resuelve fiordos; 300 m mensual (latencia ~2 meses) queda fuera del barrido semanal.
- Física con supuesto de 60 días; no medido. ERA5/física pueden estar más atrasados que CHL.
- 2016 solo tiene línea base para CHL 4 km. La ausencia de anomalía no implica ausencia de riesgo.
- No es alerta oficial ni reemplaza a IFOP/SERNAPESCA/monitoreo in situ.

> **Disclaimer:** ejercicio independiente con datos abiertos; no es una alerta oficial ni reemplaza a IFOP, SERNAPESCA ni el monitoreo de la industria. La ausencia de anomalía no implica ausencia de riesgo. No se identifica a empresas ni centros como “en riesgo”.
