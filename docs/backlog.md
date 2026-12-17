# Backlog — épicas, tickets y criterios de aceptación

**Base:** PLAN.md v2.1 · **Modalidad:** full-time, 8 semanas (S0–S8, 15-dic-2026 → 14-feb-2027) · **Total:** 8 épicas, 38 tickets

**Pivote S4 (16-dic-2026):** se acepta el no-go de alerta temprana v0 (0/3 eventos evaluables con alerta a 7–14 días; ver `reports/backtest.md`). El borrador de protocolo de alerta temprana no se publica ni ejecuta; el producto pasa a **Monitor semanal/nowcast** y **estudio de factibilidad con resultado negativo** (ADR-11, `docs/protocolo_monitoreo.md`, `reports/s4_decision.md`). E4.4/E4.5 de alerta temprana se cancelan; S5 catálogo se mantiene, S6 dashboard/boletín se reorientan a monitoreo, S7 pricing queda exploratorio/recortado y S8 cierra con release v1.0 honesta.

**Avance S5 (16-dic-2026):** E5.1 corpus de **33 fragmentos / 10 fuentes primarias** (`reports/eventos/corpus.yaml`); E5.2 extractor Gemini 3.5 Flash Lite con salida JSON/Pydantic, citas obligatorias y reintentos (`src/fan_risk/llm/`); E5.3 golden set de **20 fragmentos con etiquetas manuales** y evaluación (`reports/llm_eval.md`): **F1 = 1,00** en `taxon`, `fecha_inicio`, `fecha_fin`, `region` y `toneladas`, 0 fallos y 0 campos sin respaldo. El catálogo curado de 3 eventos (`reports/eventos/event_catalog.yaml`) tiene **revisión humana confirmada** por el usuario el 16-dic-2026 (`revision_humana=true`, E5.4 cerrado). Hallazgo: Mardones 2021/León-Muñoz 2018 sitúan Reloncaví 2016 en feb–mar; se corrigió la fecha de referencia del backtest, sin cambiar el resultado (0/3 alertas).

**Avance S6 (16-dic-2026):** E6.1 dashboard v1 con mapa de centros, resumen por ACS, series/fichas de evento, metodología, límites y disclaimer; E6.2 boletín generado por `scripts/update_monitor_weekly.py` con hash SHA-256 del protocolo, validaciones y manifiesto (`reports/monitor_weekly_manifest.json`); runbook en `docs/operacion_monitor.md`. La automatización es local: no descarga datos ni instala scheduler/publicación externa. E6.3 API no se implementa (P2). Detalle en `reports/s6_entrega.md`.
**Avance S8 (16-dic-2026):** S8 cerrado con informe técnico `reports/informe_tecnico.md`, 2 posts (`reports/posts/`), bullets de portafolio `reports/portafolio.md`, guion de video `reports/guion_video_3min.md` (grabación pendiente, E8.3 P1) y release v1.0.0 (`CHANGELOG.md`, tag `v1.0`). Tests verdes; E8.1/E8.2/E8.4/E8.5/E8.6 cubiertos salvo el video no grabado.
**Operación NRT (16-dic-2026):** capa operativa con CHL 4 km NRT (28 días ingeridos, emisión 2026-12-14, cutoff 2026-12-12); protocolo 1.1. El backtest sigue en MY. Resultado del corte: 7 anomalías fuertes en Magallanes (z 2,66–3,48), 11 sin anomalía, 3 sin dato; no es alerta temprana ni validación. Detalle en `reports/operacion_nrt.md`.
**Automatización semanal (16-dic-2026):** `.github/workflows/monitor-weekly.yml` descarga el snapshot estático `monitor-data-v1`, refresca NRT 28 d con STAC, falla si el NRT tiene >7 días, corre tests y publica dashboard/reportes en GitHub Pages. `scripts/refresh_nrt_monitor.py`, `scripts/assemble_pages_site.py`. Requiere asset estático de historia/as-of; NRT se refresca cada lunes.
**Registro prospectivo (16-dic-2026):** protocolo pre-registrado `docs/protocolo_prospectivo.md` (nowcast concurrente, no alerta temprana), inicio 2026-12-21, cierre tentativo 2027-05-31. Log por sitio/emisión en el release `monitor-data-v1`; reporte `reports/prospective/estado.md`; etiquetas oficiales en `reports/prospective/eventos_oficiales.csv`. Sin ajuste de umbrales ni imputación.
**Ampliación del catálogo de eventos (16-dic-2026):** 7 eventos nuevos con fuentes SERNAPESCA/IFOP (10 total; 49 fragmentos, 16 fuentes): Chiloé 2019, Reloncaví 2019 prealerta, Quellón 2020, Aysén 2022, Reloncaví 2023, Hornopirén 2024 y Aysén 2024. En la revisión documental del 16-dic-2026 se cotejaron las notas oficiales, se normalizaron dos grafías de taxón y las 7 fichas quedaron revisadas (`revision_humana=true`, 10/10); ver `reports/eventos/revision_ampliacion.md`. Se añadieron 5 etiquetas in-situ/oficiales en `reports/eventos/insitu_labels.csv` (revisión humana específica pendiente). Detalle en `reports/event_catalog.md`.
**C4 ampliado y pre-registro (16-dic-2026):** se agregaron los centros con coordenada de las ACS nuevas 10B, 12A, 17B, 22B y 31A/30A/30B (135 filas: 115 casos, 20 controles; 5 eventos) en `reports/spike/C4_sites_ampliado.csv`; `reloncavi_2023` reutiliza los 5 sitios de ACS 2 y la prealerta de 2019 no es desenlace. La evaluación histórica ampliada (6 eventos nuevos, 9 de mortalidad en total) se pre-registró en `docs/protocolo_evaluacion_ampliada.md` (SHA-256 `ad0bafec33d72c81cc37ea0d5eaa318d83bc2b61e7feb0c9bd1fb064d6944a9c`) y `config/asof_ampliado_v0.yaml`. Se ejecutó después de congelar el protocolo: **0/6 eventos nuevos con alerta en la ventana primaria (0/9 con los originales)**; no cumple el criterio ≥2/6. Es resultado negativo, no reabre el no-go. Detalle en `reports/evaluacion_ampliada/resultados.md`.

**Cierre v1.1.0 (17-dic-2026):** la release v1.1.0 consolida en una sola versión citable todo lo posterior a v1.0.0: capa NRT, automatización semanal, seguimiento prospectivo, catálogo revisado de 10 eventos, C4 ampliado (156 sitios) y evaluación histórica ampliada (0/6 eventos nuevos con alerta; 0/9 con originales). Versión `1.1.0` en `pyproject.toml`, `CITATION.cff` y `fan_risk.__version__`; tag/release `v1.1`. Detalle en `reports/v1.1_entrega.md`. E8.3 (video P1) sigue pendiente de grabación; no hay S9 en el plan.

**Leyenda de prioridad:** P0 = bloquea la semana · P1 = entra en release (v1.0/v1.1) · P2 = nice-to-have.
**Leyenda de estado:** `[ ]` pendiente · `[x]` hecho.

**Avance S1 (14-dic-2026):** E1.1 `dim_centro`/`dim_acs` generadas y testeadas; E1.2 crosswalk/planilla versionada; E1.3 SUBPESCA MapServer accesible y usado en C4 (fallback `dim_acs` documentado); E1.4 `C4_sites.csv`; E1.5 `data_dictionary.md` y esqueleto `dagster_project/` con asset dummy. E0.6 (post #1) queda pendiente.
**Avance S4 (16-dic-2026):** E4.1–E4.3 implementados (`src/fan_risk/eval/`, `scripts/backtest_asof.py`, `config/asof_v0.yaml`): features semanales as-of con latencias (CHL 4 km 8 d, ERA5 5 d, física 60 d supuesta) y climatología solo con años previos. Se ingirió historia CHL 4 km 2011–2015 (`chl_4km_hist`, `fact_site_day_4km_2011_2015.parquet`) para hacer evaluable 2016; 12.012 site-semanas (2016-01→2026-12). Resultado: **0/3 eventos evaluables con `alerta` en la ventana de 7–14 días**; Reloncaví 2016 (evento feb–mar) tampoco alerta (máx. `z_chl` 1,99 en enero–marzo; primer z≥2 en mayo–junio, posterior al evento); Magallanes muestra `z_chl` 2,18–3,75 a 11 días pero solo `vigilancia`, y pasa a `alerta` 4 días antes; carga de alertas fuera de eventos 91/8.388 = 1,08 %; señal índice 13,42 % vs 10,32 % de CHL solo. E4.4/E4.5 (protocolo v1.0 y modo sombra) se detienen hasta la decisión go/no-go. Detalle en `reports/backtest.md`.
**Avance S3 (16-dic-2026):** E3.2 completo: backfill GLORYS/PHY a ~21,6 m y ERA5 2016–2026 (piloto CDS 2021-04 + respaldo Open-Meteo `models=era5`, validado). `fact_physical_site_day`: 83.097 filas, 75.183 con física y estratificación (19/21 sitios; 2 controles de Magallanes sin física). `fact_atmosfera_site_day/week`: 83.097 / 11.886 filas. `fact_ambient_site_week`: 11.991 filas con CHL + física 20 m + ERA5. Corrida final `risk_site_week`: 8.332 `normal`, 1.669 `vigilancia`, 213 `alerta`, 1.777 `sin_dato`; 212 alertas en sitios del grupo Magallanes 2026 y 1 en Comau 2021, 178 de ellas en 2016–2025 (revisar umbrales en S4; no es validación). Detalle en `reports/s3_indice.md`.
**Avance S3 (15-dic-2026, II):** E3.3 implementado como esqueleto (`config/index_v0.yaml`, `src/fan_risk/index.py`, tests): niveles alerta/vigilancia/normal/sin_dato, persistencia de 2 semanas, precursores y explicación JSON. E3.2 iniciado: extracción física sitio-día desde GLORYS/PHY completo en superficie (píxel oceánico más cercano ≤0,5°, distancia reportada; 83.097 filas GLORYS 2016–2026, 90,5 % con dato; 19/21 sitios; controles de Magallanes sin física). También se generó `fact_ambient_site_week` parcial (CHL+física, ERA5/estratificación NaN) y una corrida preliminar de `risk_site_week`. Pendiente: 20 m/estratificación, ERA5 y regenerar el índice final. Detalle en `reports/s3_indice.md`.
**Avance S3 (15-dic-2026):** E3.1 inicial implementado sobre CHL 300 m/4 km: agregación por sitio, climatología propia leave-one-year-out, `z` robusta y tablas `fact_anomaly_site_week` (11.991 filas) y `fact_anomaly_site_month` (2.667 filas); tests unitarios nuevos. E2.6 parcial: baseline propia generada, falta integrar el producto oficial de climatología. Primer resumen de casos Comau 2021 / Reloncaví 2016 / Magallanes 2026 en `reports/s3_senal.md`; E3.4/E3.5 con figuras iniciales y notebook reproducible (`reports/s3/*.png`, `notebooks/s3_casos.ipynb`). E3.2/E3.3 con tablas parciales; faltan 20 m/estratificación, ERA5 y regenerar `risk_site_week`.
**Avance S2 (15-dic-2026):** E2.1/E2.5: **300 m completo** (2.667 particiones = 21 sitios × 127 meses; 866.394 filas, 277.289 válidas) con lectura optimizada por caja de evento; **4 km completo** (3.993 particiones, 441.593.856 filas, 204.521.549 válidas, 1,7 GB) por API CMEMS; E2.2 piloto NRT 4 km; **E2.3** superficie completa: GLORYS 130 meses (2016-01→2026-10) y PHY 24 meses (2024-11→2026-10); falta 20 m/estratificación; **E2.4** script ERA5 listo; piloto 2021-04 completo (95.550 filas). Pendientes: actualización 4 km posterior al 2026-06-18, NRT 300 m, 20 m/estratificación física, ERA5 backfill completo, E2.6 y Dagster real. Detalle en `reports/s2_ingesta.md`.

---

## E0 — Fundaciones (S0, 15–20 dic) · 6 tickets

| ID | Ticket | Criterio de aceptación | P | Dep. |
|---|---|---|---|---|
| E0.1 | Repo público + CI | `git init`, README, licencia MIT, GitHub Actions corriendo `pytest` en un PR de prueba | P0 | — |
| E0.2 | Cuentas y credenciales | CMEMS, CDS (ERA5), Gemini API key, (GCP solo si se usa); secretos en `.env` no versionado | P0 | — |
| E0.3 | `docs/adr/` ADR-01…10 | 10 ADRs en formato contexto/decisión/consecuencias; cada uno cita §3 del PLAN | P0 | — |
| E0.4 | Spike C1–C4 | `reports/spike/` con las 4 evidencias y pesos medidos vs umbral | P0 | E0.1 |
| E0.5 | Memo go/no-go | `reports/memo_go_no_go.md` con decisión y tag `spike-go` o `spike-pivot` | P0 | E0.4 |
| E0.6 | Post #1 | "El hallazgo de resolución: 4 km vs 300 m en un fiordo chileno" publicado | P1 | E0.4 |

## E1 — Sitios y datos base (S1, 21–27 dic) · 5 tickets

| ID | Ticket | Criterio de aceptación | P | Dep. |
|---|---|---|---|---|
| E1.1 | `dim_centro` + `dim_acs` | 1.354 centros y 83 ACS como Parquet; sin duplicados; columnas tipadas; test de conteo | P0 | E0.5 |
| E1.2 | Crosswalk centro↔ACS + snapshot | Planilla FAN versionada con fecha en `data/raw/sernapesca/`; join ≥ 95 % (C1) | P0 | E1.1 |
| E1.3 | Concesiones / respaldo | Si SUBPESCA no está accesible, usar `dim_acs` como respaldo y documentarlo en `docs/fuentes.md` | P1 | E1.1 |
| E1.4 | Sitios de caso + controles | `reports/spike/C4_sites.csv`: ≥3 sitios de caso + 2 controles por evento, con centro/ACS y fuente | P0 | E1.2 |
| E1.5 | `data_dictionary.md` + Dagster skeleton | Diccionario de cada tabla/columna; `dagster_project/` con un asset dummy que corre | P0 | E1.1 |

## E2 — Ingesta completa (S2, 28 dic–3 ene) · 6 tickets

| ID | Ticket | Criterio de aceptación | P | Dep. |
|---|---|---|---|---|
| E2.1 | Ingesta MY 4 km y 300 m | Assets descargan y recortan 40–56°S/66–78°O; Parquet particionado por año/mes | P0 | E1.5 |
| E2.2 | Ingesta NRT 4 km y 300 m | Mismo pipeline; latencia medida y registrada | P0 | E2.1 |
| E2.3 | Ingesta GLORYS12V1 + PHY | SST, salinidad, MLD, corrientes; ventana correcta (PHY solo últimos 2 años) | P0 | E2.1 |
| E2.4 | Ingesta ERA5/ERA5T | Viento, ssrd, tp, t2m; 0,25°; recorte a la zona | P0 | E2.1 |
| E2.5 | Tests de calidad de datos | No nulos donde no debe haberlos (p. ej. coords); `coverage_frac` reportado; flags aplicados; ningún valor imputado sin marca | P0 | E2.1–E2.4 |
| E2.6 | Climatología precomputada integrada | Asset consume `..._multi-climatology-4km_P1D` y la expone como baseline | P1 | E2.1 |

## E3 — Señal + casos (S3, 4–10 ene) · 6 tickets

| ID | Ticket | Criterio de aceptación | P | Dep. |
|---|---|---|---|---|
| E3.1 | Anomalía de clorofila | `y=log10(CHL+0.1)`, climatología mediana ±15 d, z con MAD; tests unitarios con serie sintética | P0 | E2.5 |
| E3.2 | Features físicas y atmosféricas | SST, salinidad, estratificación, viento, ssrd, lluvia 7–14 d; tabla `fact_ambient_site_week` | P0 | E2.3, E2.4 |
| E3.3 | Índice v0 + explain | 3 niveles (Normal/Vigilancia/Alerta) con pesos en YAML; contribución de variables por nivel | P0 | E3.1, E3.2 |
| E3.4 | Caso Comau 2021 | Figura 300 m vs 4 km, serie temporal, valores; notebook reproducible | P0 | E3.1 |
| E3.5 | Caso Reloncaví 2016 | Igual que E3.4 | P0 | E3.1 |
| E3.6 | Lanzamiento público | Dashboard v0.1 desplegado + post #2 + repo público con README entendible en 5 min | P0 | E3.3 |

## E4 — Backtest as-of + protocolo (S4, 11–17 ene) · 5 tickets

| ID | Ticket | Criterio de aceptación | P | Dep. |
|---|---|---|---|---|
| E4.1 | `backtest_asof.py` | Cada predicción usa solo datos con timestamp ≤ t; test que verifica que no hay leakage | P0 | E3.3 |
| E4.2 | Métricas | Recall por evento, lead time, carga de alertas, acierto espacial; tabla vs baseline | P0 | E4.1 |
| E4.3 | Informe de backtest | `reports/backtest.md` con estudio de casos + rangos; sin AUC/accuracy; límites explícitos | P0 | E4.2 |
| E4.4 | Protocolo publicado | `docs/protocolo_piloto.md` v1.0 con fecha y hash SHA-256 en repo y boletín | P0 | E4.3 |
| E4.5 | Modo sombra operando | Primer boletín semanal emitido y archivado antes del desenlace; cron en GH Actions | P0 | E4.4 |

## E5 — Catálogo LLM (S5, 18–24 ene) · 4 tickets

| ID | Ticket | Criterio de aceptación | P | Dep. |
|---|---|---|---|---|
| E5.1 | Corpus | ≥20 fragmentos de SERNAPESCA, IFOP, papers y prensa, con URL y fecha | P0 | E1.5 |
| E5.2 | Extractor con citas + Pydantic | Esquema §7.5; sin cita ⇒ `null`; validación y reintento; cached | P0 | E5.1 |
| E5.3 | Golden set + evaluación | 20–30 ítems etiquetados a mano; F1 ≥ 0,90 en fechas/números/región; **0 campos sin cita** | P0 | E5.2 |
| E5.4 | `event_catalog.parquet` revisado | Revisión humana completa; `revision_humana=true` en todas las filas | P0 | E5.3 |

## E6 — Producto (S6, 25–31 ene) · 3 tickets

| ID | Ticket | Criterio de aceptación | P | Dep. |
|---|---|---|---|---|
| E6.1 | Dashboard v1 | Mapa de centros + resumen por ACS, series, fichas de evento, metodología, límites y disclaimer | P0 | E3.6 |
| E6.2 | Boletín semanal automatizado | Se genera semanalmente; incluye estado/nowcast (no predicción), disclaimer y hash del protocolo | P1 | E4.5 |
| E6.3 | API / FastAPI | Endpoint `/risk?site=`; solo si el tiempo alcanza | P2 | E6.1 |

## E7 — Pricing + prueba externa (S7, 1–7 feb) · 3 tickets

| ID | Ticket | Criterio de aceptación | P | Dep. |
|---|---|---|---|---|
| E7.1 | Nota paramétrica | 3–4 pp: `risk_index` vs `parametric_trigger`, 2–3 triggers, payout, basis risk, descargo | P0 | E4.2 |
| E7.2 | Frecuencia y severidad | Excedencias 1997–2026 (intervalos amplios); severidad por escenario, rango no punto | P0 | E7.1 |
| E7.3 | Validación Magallanes 2026 | Análisis a 300 m del evento oct-2026; ¿el índice habría alertado? | P0 | E3.3 |

## E8 — Cierre (S8, 8–14 feb) · 6 tickets

| ID | Ticket | Criterio de aceptación | P | Dep. |
|---|---|---|---|---|
| E8.1 | Tests y docs | `pytest` verde; README, `data_dictionary`, `fuentes.md` actualizados | P0 | E2–E7 |
| E8.2 | Reporte técnico | 6–10 pp con método, resultados, límites y lecciones | P0 | E8.1 |
| E8.3 | Video 3 min | Demo del dashboard + explicación del método | P1 | E6.1 |
| E8.4 | 2 posts finales | Uno técnico, uno de cierre/lecciones | P1 | E8.2 |
| E8.5 | Bullets CV/LinkedIn | 3 bullets con números verificables | P1 | E8.2 |
| E8.6 | Release v1.0 | Tag `v1.0`, changelog, repo público | P0 | E8.1–E8.5 |

---

## Orden de ejecución sugerido (lo que pediste)

1. **E0 primero, y dentro de E0: E0.1 → E0.4 → E0.5.** El repo y CI antes que nada (2 h); luego el spike (C1–C4, 3 días); el memo go/no-go congela la decisión. Sin tag `spike-go`, no se empieza E1.
2. **E1 en cuanto haya GO.** La unidad de análisis (centros↔ACS) es el cuello de botella de todo lo demás; si falla C1/C4, se pivota aquí y no después.
3. **E2 en bloque** (ingesta). Es la semana más mecánica y la que más se puede paralelizar con `dask`; no mezclar con análisis.
4. **E3 → E4 seguidos.** La señal se construye y se evalúa con el mismo código de features; el protocolo (E4.4) se congela **antes** de emitir el primer boletín (E4.5). Este es el punto de no retorno del piloto.
5. **E5 en paralelo con E6** si el tiempo aprieta: el catálogo LLM no bloquea el dashboard, pero sí la nota paramétrica (E7).
6. **E6 → E7 → E8.** El lanzamiento público (E3.6, 10-ene) es deliberado: debe existir algo público antes de las entrevistas de mediados de enero. E7 y E8 se pueden solapar si el dashboard ya está estable.
7. **Lo que NO se adelanta:** pricing (E7) no empieza hasta que el backtest (E4) esté cerrado; el catálogo LLM (E5) no bloquea E3/E4; la API (E6.3) es P2 y se corta si el tiempo no alcanza.

**Ruta crítica:** E0 → E1 → E2 → E3 → E4 → E6 → E8. Todo lo demás (E5, E7, E6.2, E6.3) es paralelizable o recortable.
