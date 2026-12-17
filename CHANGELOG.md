# Changelog

## v1.1.0 — 2026-12-17

Consolida en una versión citable todo el trabajo posterior a v1.0.0. No cambia el no-go de alerta temprana ni la regla del índice v0; reencuadra el producto como monitor semanal/nowcast con evidencia ampliada.

### Operación, automatización y seguimiento

- Capa operativa CHL 4 km NRT (latencia medida 1,96 días; cutoff 2026-12-12) con MY como fallback y para el backtest; corte 2026-12-14: 7 anomalías fuertes en Magallanes, 11 sin anomalía y 3 sin dato. `anomalia_fuerte` no es alerta.
- Protocolo de monitoreo 1.1; ingestión NRT de 28 días y scripts `build_nrt_live_monitor.py` y `update_monitor_weekly.py`.
- Automatización semanal en `.github/workflows/monitor-weekly.yml` (lunes 12:30 UTC): refresca NRT, valida frescura, corre tests, registra la emisión prospectiva y publica en GitHub Pages. Ver `reports/operacion_nrt.md`.
- Seguimiento prospectivo 2026–27 pre-registrado (`docs/protocolo_prospectivo.md`): nowcast concurrente, log semanal en release y reporte público; la primera emisión prospectiva es 2026-12-21 y el cierre tentativo 2027-05-31.

### Catálogo revisado, C4 ampliado y evaluación histórica

- Catálogo S5 revisado: **10 eventos, 49 fragmentos de 16 fuentes, 10/10 con `revision_humana=true`**; las 7 fichas nuevas se cotejaron con las notas oficiales y se normalizaron dos grafías de taxón. Ver `reports/eventos/revision_ampliacion.md` y `reports/event_catalog.md`.
- 5 etiquetas in-situ/oficiales en `reports/eventos/insitu_labels.csv`; auditoría de citas en `tests/test_insitu.py`.
- C4 ampliado: 135 sitios nuevos (115 casos, 20 controles) en ACS 10B, 12A, 17B, 22B y 31A/30A/30B; `reloncavi_2023` reutiliza ACS 2. Ver `reports/spike/C4_ampliado.md`.
- Evaluación histórica ampliada pre-registrada (`docs/protocolo_evaluacion_ampliada.md`, SHA-256 `ad0bafec33d72c81cc37ea0d5eaa318d83bc2b61e7feb0c9bd1fb064d6944a9c`) y ejecutada con 156 sitios: **0/6 eventos nuevos con alerta en la ventana primaria (0/9 con los originales)**; carga 210/66.622 = 0,32 % en el C4 ampliado. Resultado negativo; no reabre el no-go. Ver `reports/evaluacion_ampliada/resultados.md`.

### Cierre y trazabilidad

- Versión `1.1.0` en `pyproject.toml`, `CITATION.cff` y `fan_risk.__version__`; este changelog, `reports/v1.1_entrega.md` y `reports/informe_tecnico.md` (adenda v1.1.0) describen el estado vigente. La release v1.1 incluye el cierre sin ambigüedad respecto de v1.0.
- Guion del video actualizado a v1.1.0; **E8.3 (P1) sigue pendiente de grabación por el autor**. No se incluye video sintético.

## v1.0.0 — 2026-12-16

### Producto

- Monitor semanal/nowcast de FAN para 21 centros C4 (Los Lagos y Magallanes), con
  estados descriptivos (`sin_dato`, `sin_anomalia`, `anomalia_moderada`,
  `anomalia_fuerte`, `anomalia_fuerte_sostenida`), frescura de fuentes y sin imputación.
- Dashboard v1 estático: mapa de centros, resumen por ACS, búsqueda semanal, fichas de
  evento, metodología, límites y disclaimer.
- Boletín semanal con hash SHA-256 del protocolo y automatización local mediante
  `scripts/update_monitor_weekly.py`; manifiesto de artefactos en
  `reports/monitor_weekly_manifest.json`.
- Documentación de operación en `docs/operacion_monitor.md`.

### Estudio de factibilidad

- Backtest as-of de 12.012 sitio-semanas (2016–2026) y 3 eventos.
- Resultado negativo: **0/3 eventos evaluables con alerta a 7–14 días**; carga de
  alertas fuera de eventos 91/8.388 = 1,08 %. No se ajustaron umbrales.
- Producto reencuadrado: el proyecto no se presenta como sistema de alerta temprana
  validado. La conclusión es que la hipótesis no está validada con estos datos y esta
  regla; no que el problema sea imposible.

### Catálogo y trazabilidad

- Catálogo de 3 eventos con 33 fragmentos de 10 fuentes primarias, esquema Pydantic
  y cita textual por campo; revisión humana confirmada (`revision_humana=true`).
- Extractor LLM con JSON/Pydantic, reintentos y citas obligatorias; evaluación con
  golden set de 20 fragmentos: F1 = 1,00 en taxón, fechas, región y toneladas;
  0 campos sin respaldo.

### Cierre

- Informe técnico `reports/informe_tecnico.md` (v1.0.0).
- Dos posts y bullets de portafolio en `reports/posts/` y `reports/portafolio.md`.
- Guion del video de 3 minutos en `reports/guion_video_3min.md`; grabación pendiente
  (no se incluye video sintético).
- API E6.3 omitida por prioridad P2. S7 (pricing paramétrico) queda exploratorio o
  recortado ante la ausencia de señal validada.

### Limitaciones conocidas

- Tres eventos, resultados históricos y no prospectivos.
- 4 km diario no resuelve fiordos; 300 m mensual tiene ~2 meses de latencia y queda
  fuera del barrido semanal.
- La física usa un supuesto de latencia de 60 días; ERA5 y física pueden quedar
  atrasados respecto de CHL.
- No es una alerta oficial; la ausencia de anomalía no implica ausencia de riesgo.
- La generación semanal es local: no descarga datos ni instala un scheduler/publicación
  externa. La ingesta y el as-of deben actualizarse antes de ejecutarla.

## v0.1.0 — versión de investigación previa

- Ingesta, índice v0, backtest as-of, dashboard inicial, pivote a monitor semanal y
  catálogo de eventos con citas. Ver el historial de git y los informes de S0–S6.
