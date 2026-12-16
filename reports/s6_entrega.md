# S6 — Producto: dashboard v1 y boletín semanal automatizado

> **Actualización operativa posterior (16-dic-2026):** el corte vivo del monitor usa CHL 4 km NRT (latencia medida 1,96 d), con corte 2026-12-12 y 7 anomalías fuertes en Magallanes; el backtest y las cifras de este informe siguen usando MY 4 km. Ver `reports/operacion_nrt.md`.

**Fecha:** 16-dic-2026 · **Estado:** E6.1 y E6.2 implementados (automatización local); E6.3 (API) no se implementa por ser P2.

## Entregables

- **Dashboard v1:** `reports/dashboard/index.html`
  - Mapa de centros C4 por estado, con ACS visible en el tooltip.
  - Resumen por evento/ACS (centros, casos, anomalía, sin anomalía, sin dato, z máximo).
  - Búsqueda semanal de los 21 centros.
  - Fichas de evento con taxón, región, período y tonelaje del catálogo revisado.
  - Metodología, frescura, resultado negativo S4, límites y disclaimer.
- **Boletín:** `reports/monitor_semanal.md`, generado con el mismo script; incluye tabla
  con ACS, hash del protocolo, fecha de generación, metodología, límites y disclaimer.
- **Automatización local:** `scripts/update_monitor_weekly.py`
  - ejecuta el build;
  - valida hash del protocolo y secciones obligatorias;
  - escribe `reports/monitor_weekly_manifest.json` con hashes de los artefactos.
- **Runbook:** `docs/operacion_monitor.md`.
- **Tests:** `tests/test_monitor_outputs.py` comprueba la sincronización artefacto-protocolo.

## Corte de referencia

- Emisión as-of: 2026-12-14.
- CHL 4 km hasta 2026-12-06; ERA5 y física hasta 2026-10-31.
- 21 centros: **7 anomalía moderada**, **11 sin anomalía**, **3 sin dato**.
- Protocolo 1.0; SHA-256 `bd6dae2793a320e6e3298ae44f667eadf850781d52b6a487fd76f49024d05292`.

## Límites de S6

- El script no descarga datos ni actualiza el as-of; asume que la ingesta y el cálculo
  as-of ya corrieron. Sin datos nuevos, el corte anterior permanece.
- No se instaló scheduler (cron/launchd) ni publicación externa. El runbook deja el
  comando y un ejemplo de cron; la programación efectiva es una decisión operativa.
- El mapa no dibuja polígonos de concesión: muestra centros y resume por ACS. La
  fuente C4 no incluye polígonos; no se inventan.
- El boletín no contiene una “predicción”: tras el no-go S4, publica estado observado y
  frescura. El ticket E6.2 se reorientó a estado/nowcast.
- La API E6.3 queda fuera por ser P2 y no bloquear el cierre.

## Siguiente

**S8:** tests finales, reporte técnico de cierre, video/demo y release honesta. S7
(pricing) queda exploratorio/recortado según el pivote.
