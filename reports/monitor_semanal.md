# Monitor semanal FAN — emisión 2026-12-14

**Tipo:** monitoreo / nowcast semanal de condiciones observadas. **No es alerta temprana validada.** El estudio de factibilidad S4 encontró 0/3 eventos evaluables con alerta en 7–14 días; ver [reports/backtest.md](backtest.md).

**Fuente CHL:** corte operativo con NRT 4 km; la serie histórica de casos usa MY 4 km as-of. El backtest de factibilidad sigue en MY.

**Protocolo:** [docs/protocolo_monitoreo.md](../docs/protocolo_monitoreo.md) · **SHA-256:** `8f1dc70497e0bdd7ddd91d18813170c0a682405e693eac2bbd498295ef1149bf` · **Generado:** 2026-12-16 18:39 UTC.

**Corte:** 2026-12-14 · **CHL 4 km NRT hasta:** 2026-12-12 · **ERA5 hasta:** 2026-10-31 · **Física:** último dato 2026-10-31, latencia supuesta 60 días.

## Resumen

- 21 centros C4 monitorizados.
- 7 sitios con anomalía moderada o mayor; 11 sin anomalía; 3 sin dato.
- Las categorías son descriptivas; no son una alerta ni un pronóstico. Los huecos no se imputan.

## Búsqueda semanal — último corte

| Centro | Evento | Rol | ACS | Estado CHL | z CHL | Cobertura | Semanas z≥2 |
|---|---|---|---|---|---:|---:|---:|
| 120155 | magallanes_2026 | caso | 43B | Anomalía fuerte | 3.48 | 33% | 1 |
| 120172 | magallanes_2026 | caso | 43B | Anomalía fuerte | 3.48 | 33% | 1 |
| 120151 | magallanes_2026 | caso | 43B | Anomalía fuerte | 3.27 | 50% | 1 |
| 120173 | magallanes_2026 | caso | 43A | Anomalía fuerte | 3.19 | 33% | 1 |
| 120171 | magallanes_2026 | caso | 43B | Anomalía fuerte | 3.11 | 33% | 1 |
| 120153 | magallanes_2026 | caso | 43A | Anomalía fuerte | 3.04 | 56% | 1 |
| 120181 | magallanes_2026 | caso | 43A | Anomalía fuerte | 2.66 | 67% | 1 |
| 120008 | magallanes_2026 | control | 44 | Sin anomalía | 0.21 | 17% | 0 |
| 120054 | magallanes_2026 | control | 44 | Sin anomalía | 0.21 | 17% | 0 |
| 100124 | reloncavi_2016 | caso | 2 | Sin anomalía | -0.69 | 25% | 0 |
| 103966 | reloncavi_2016 | caso | 2 | Sin anomalía | -0.72 | 100% | 0 |
| 103312 | comau_2021 | control | 16 | Sin anomalía | -0.81 | 50% | 0 |
| 104187 | comau_2021 | control | 16 | Sin anomalía | -0.92 | 50% | 0 |
| 102262 | reloncavi_2016 | caso | 2 | Sin anomalía | -0.99 | 50% | 0 |
| 100206 | reloncavi_2016 | control | 3A | Sin anomalía | -1.03 | 33% | 0 |
| 102013 | comau_2021 | caso | 17A | Sin anomalía | -1.05 | 33% | 0 |
| 101293 | comau_2021 | caso | 17A | Sin anomalía | -1.10 | 33% | 0 |
| 102077 | comau_2021 | caso | 17A | Sin anomalía | -1.11 | 25% | 0 |
| 100194 | reloncavi_2016 | control | 3A | Sin dato | — | 0% | 0 |
| 102082 | comau_2021 | caso | 17A | Sin dato | — | 0% | 0 |
| 102083 | comau_2021 | caso | 17A | Sin dato | — | 0% | 0 |

## Lectura

Sitios con anomalía moderada o mayor: 120155 (magallanes_2026, caso, z=3.48); 120172 (magallanes_2026, caso, z=3.48); 120151 (magallanes_2026, caso, z=3.27); 120173 (magallanes_2026, caso, z=3.19); 120171 (magallanes_2026, caso, z=3.11); 120153 (magallanes_2026, caso, z=3.04); 120181 (magallanes_2026, caso, z=2.66). Las categorías son descriptivas y no constituyen una alerta temprana validada; el backtest as-of no cumplió el criterio de 7–14 días. El dashboard está en [reports/dashboard/index.html](dashboard/index.html).

**Registro prospectivo 2026–27:** [estado.md](prospective/estado.md).

## Metodología

El monitor usa la anomalía robusta semanal de CHL 4 km (`z_chl`) del último corte as-of disponible y reporta la frescura de CHL, ERA5 y física. No imputa huecos ni emite predicciones a 7–14 días. Los estados (`sin_dato`, `sin_anomalia`, `anomalia_moderada`, `anomalia_fuerte`, `anomalia_fuerte_sostenida`) son descriptivos; no son una alerta operacional. La emisión se genera con el protocolo hasheado arriba y se regenera con `scripts/update_monitor_weekly.py`.

## Límites

- 4 km diario no resuelve fiordos; 300 m mensual (latencia ~2 meses) queda fuera del barrido semanal.
- Física con supuesto de 60 días; no medido. ERA5/física pueden estar más atrasados que CHL.
- 2016 solo tiene línea base para CHL 4 km. La ausencia de anomalía no implica ausencia de riesgo.
- No es alerta oficial ni reemplaza a IFOP/SERNAPESCA/monitoreo in situ.

> **Disclaimer:** ejercicio independiente con datos abiertos; no es una alerta oficial ni reemplaza a IFOP, SERNAPESCA ni el monitoreo de la industria. La ausencia de anomalía no implica ausencia de riesgo. No se identifica a empresas ni centros como “en riesgo”.
