# S4 — Backtest as-of y estudio de factibilidad (E4.1–E4.3)

**Fecha:** 16-dic-2026 · **Estado:** E4.1–E4.3 implementados y ejecutados con historia CHL 4 km 2011–2015 para hacer evaluable Reloncaví 2016. El resultado **no cumple** el criterio de éxito pre-registrado para el nivel Alerta. **Decisión (16-dic-2026):** se acepta el no-go y se pivota a un **monitor semanal/nowcast** y un **estudio de factibilidad con resultado negativo** (ADR-11, `reports/s4_decision.md`); E4.4/E4.5 de alerta temprana se cancelan. **No es una validación prospectiva.**


> **Evaluación ampliada (16-dic-2026):** tras pre-registrar `docs/protocolo_evaluacion_ampliada.md`, se evaluaron 6 eventos nuevos con 156 sitios CHL 4 km. Resultado: **0/6 eventos nuevos con alerta en la ventana 7–14 d** (0/9 con los originales); carga 210/66.622 = 0,32 % en el C4 ampliado. Es replicación histórica negativa y no reabre este no-go. Ver `reports/evaluacion_ampliada/resultados.md`.

## Qué se implementó

- `src/fan_risk/eval/asof.py`: features semanales as-of; cada fila es una emisión del lunes `week_start`. Cada fuente usa el último día disponible (`week_start − latencia`) y una ventana móvil de 7 días. La climatología se recalcula con `only_prior_years=True` (solo años anteriores; no usa el año objetivo ni años futuros).
- `src/fan_risk/eval/metrics.py`: alerta con persistencia, evaluación por evento, lead time, carga fuera de eventos, comparación de reglas y barrido de umbrales/persistencia.
- `scripts/backtest_asof.py`: orquesta y escribe `data/processed/backtest_asof_site_week.parquet`, `reports/backtest_asof_eventos.csv`, `reports/backtest_asof_reglas.csv` y `reports/backtest_asof_sensibilidad.csv`.
- **Historia previa a 2016:** se ingirió 4 km MY `2011-01-01→2015-12-31` (1.826 días, ≈201,9 M filas-píxel; producto `202611`) y se agregó a sitio-día con `scripts/build_site_day_4km.py` (`fact_site_day_4km_2011_2015.parquet`: 38.346 filas, 21 sitios, cobertura media 34,9 %). `scripts/backtest_asof.py --chl-history ...` concatena esa serie con la de 2016–2026. Es solo CHL 4 km: ERA5 y física no tienen historia previa a 2016, así que sus `z` de 2016 quedan `NaN` y 2016 no entra en la comparación de precursores.
- `config/asof_v0.yaml`: latencias y fechas de evento. Latencias: CHL 4 km MY **8 días**, ERA5T **5 días**, física **60 días** (supuesto conservador; ADR-04 no fija latencia de GLORYS y el dato más reciente descargado —2026-10-31— se obtuvo 46 días después). El CHL 300 m no entra al índice v0; queda fuera del as-of.
- Test de fuga en CI (`tests/test_asof.py`): alterar datos posteriores al corte no cambia los features de la emisión; `tests/test_climatology.py` verifica que el año objetivo y los futuros no entran en la línea base. `tests/test_site_series.py` cubre la agregación 4 km sitio-día.

## Tabla as-of

**12.012 filas** = 21 sitios × 572 emisiones semanales (2016-01-04 → 2026-12-14). La serie histórica 2011–2015 es la línea base de 2016; sin ella, 2016 no sería evaluable.

| Nivel | Filas |
|---|---:|
| `normal` | 8.607 |
| `sin_dato` | 1.780 |
| `vigilancia` | 1.412 |
| `alerta` | 213 |

`z_chl` está disponible en 10.286 site-semanas; 10.232 quedan evaluables para el índice (cobertura ≥ 0,15). Faltan `z_chl` en 1.726 filas, `wind_z`/`ssrd_z` en 1.239, `tp7d_z` en 1.323 y `stratification_z` en 2.303 (sin historia de ERA5/física en 2016, más los dos controles de Magallanes sin física). No se imputa.

## Eventos

Ventana primaria: alerta entre **7 y 14 días antes** de la fecha de evento. La fecha exacta se toma de SERNAPESCA para Comau (2-abr-2021) y Magallanes (9-oct-2026) con `date_exact=true`; para Reloncaví, Mardones (2021) y León-Muñoz (2018) sitúan el evento en el **verano austral 2016 (febrero–marzo)** y se usa el 1-mar como referencia (`date_exact=false`). La fecha anterior de abril-2016 queda corregida por el catálogo S5 (`reports/eventos/event_catalog.yaml`).

| Evento | Fecha | Emisiones en ventana | Evaluable | Casos evaluables | Casos alertados | Lead time | Alerta en 0–30 d |
|---|---|---:|---|---:|---:|---:|---|
| Reloncaví 2016 | 2016-03-01 | 1 | sí | 3 de 3 | 0 | — | no |
| Comau 2021 | 2021-04-02 | 1 | sí | 3 de 5 | 0 | — | no |
| Magallanes 2026 | 2026-10-09 | 1 | sí | 7 de 7 | 0 | — | **sí, 4 días antes** |

- **Reloncaví 2016:** ahora evaluable con la línea base 2011–2015. En la emisión de la ventana (2016-02-22, lead 8) los 3 casos tienen `z_chl` entre 0,22 y 0,40; el control con dato es 0,38 y el control 100194 es `sin_dato` por cobertura 0. No hubo alerta ni vigilancia. En enero–marzo de 2016 el máximo de `z_chl` en casos fue **1,99** (emisión 2016-01-11), por debajo de 2; el primer cruce de `z ≥ 2` en casos de Reloncaví aparece en mayo–junio de 2016, después del evento. La conclusión de “sin alerta en la ventana” no depende de un único lunes.
- **Comau 2021:** 3 de 5 casos con dato, `z_chl` máximo 0,84; los otros 2 son `sin_dato` por cobertura 0. Sin alerta, vigilancia ni señal previa en 30 días.
- **Magallanes 2026:** en la ventana los 7 casos tienen `z_chl` entre 2,18 y 3,75 y `risk_level=vigilancia`; no es `alerta` porque solo hay una semana con `z_chl ≥ 2` y la regla exige dos consecutivas. Los controles quedan normales. La semana siguiente (emisión 2026-10-05) los 7 casos pasan a `alerta`: **4 días antes** del evento. La señal fuerte existía a 11 días, pero la persistencia de 2 semanas impidió el nivel Alerta en la ventana primaria.
- **Racha de alertas as-of:** hay 213 alertas en la tabla as-of (2016: 80; 2017–2025: 91; 2026: 42). De las de 2016, 75 pertenecen a sitios del grupo Magallanes 2026 y 5 a Reloncaví 2016; no son la alerta de la ventana del evento de febrero–marzo. Las 91 de 2017–2025 son las que cuentan para la carga fuera de eventos.

## Métricas

Con **3 eventos evaluables**, no se calculan AUC ni accuracy; se describen casos y rangos.

| Regla | Eventos evaluables | Eventos con señal | Recall | Site-semanas fuera de eventos | Señales fuera de eventos | Tasa fuera de eventos |
|---|---:|---:|---:|---:|---:|---:|
| Índice v0, `alerta` | 3 | 0 | 0,00 | 8.388 | 91 | 1,08 % |
| Baseline “solo clorofila”, `alerta` | 3 | 0 | 0,00 | 8.388 | 91 | 1,08 % |
| Índice v0, `vigilancia+alerta` | 3 | 1 | 0,33 | 8.388 | 1.126 | 13,42 % |
| Baseline CHL, señal (`z_chl ≥ 1`) | 3 | 1 | 0,33 | 8.388 | 866 | 10,32 % |
| Precursor viento baja | 2 | 1 | 0,50 | 8.370 | 369 | 4,41 % |
| Precursor radiación alta | 2 | 0 | 0,00 | 8.370 | 182 | 2,17 % |
| Precursor lluvia 7 d baja | 2 | 0 | 0,00 | 8.298 | 676 | 8,15 % |
| Precursor estratificación alta | 2 | 1 | 0,50 | 7.304 | 3.011 | 41,22 % |

Los precursores tienen 2 eventos evaluables (no 3) porque 2016 no tiene historia de ERA5/física; su comparación no incluye Reloncaví 2016. Los denominadores de carga son los site-semanas evaluables para cada regla.

Lectura:

- El nivel Alerta v0 **no detectó ninguno de los 3 eventos evaluables** en la ventana de 7–14 días (recall 0/3). El objetivo pre-registrado era ≥1–2 eventos con alerta ≥7 días antes; no se cumple.
- Magallanes tuvo una anomalía fuerte de CHL a 11 días, pero el nivel Alerta requiere persistencia de 2 semanas y solo se emitió a 4 días. Es una limitación de la regla, no un fallo de datos.
- El índice v0 no mejora al baseline solo-clorofila en Alerta: por construcción ambos son la misma regla. En señal (`vigilancia+alerta`) el recall es el mismo (0,33) con más carga (13,42 % vs 10,32 %). Los precursores individuales detectan eventos distintos (viento y estratificación) pero con cargas fuera de eventos que no justifican usarlos solos; radiación y lluvia no detectan ninguno de los 2 eventos evaluables.
- Carga de alertas fuera de eventos (2017–2025): **91/8.388 = 1,08 %**; 1.462 site-semanas `sin_dato` en el período. Hay 213 alertas as-of en total, con 80 en 2016 y 42 en 2026.
- Sensibilidad: con `persistencia=1` el recall sube a 1/3 (Magallanes) pero la tasa de alerta fuera de eventos sube a 4,72 % con z≥2; con z≥1,5 y persistencia 1 es 6,37 %. No se adopta: sería un cambio post hoc. Ver tabla completa en `reports/backtest_asof_sensibilidad.csv`.

| z ≥ | Persistencia | Recall | Alerta fuera de eventos (z≥2) |
|---:|---:|---:|---:|
| 2,0 | 1 | 1/3 | 4,72 % |
| 2,0 | 2 (regla vigente) | 0/3 | 1,08 % |
| 2,0 | 3 | 0/3 | 0,19 % |

## Límites

- **2016 depende de una fecha aproximada:** las fuentes sitúan el evento en febrero–marzo de 2016 y se usa el 1-mar como referencia. En enero–marzo ningún caso supera z=1,99; el primer cruce de z≥2 aparece en mayo–junio. La fecha exacta de mortalidad no está verificada.
- **Historia 2011–2015:** solo se extendió CHL 4 km. Para 2016 no hay `wind_z`, `ssrd_z`, `tp7d_z` ni `stratification_z` as-of; el índice Alerta no los necesita, pero la comparación de precursores en 2016 no es posible.
- **Latencia física de 60 días:** supuesto no medido; no afecta el nivel Alerta (solo CHL), pero afecta vigilancia/precursores. Hay que medirla o usar PHY para el período reciente.
- **Sin 300 m en el as-of:** el índice v0 no usa `z_chl_300m`; el producto mensual llega con ~2 meses y no es apto para alerta temprana. Es análisis retrospectivo (S7).
- **n = 3 eventos (2 para precursores):** no se reporta accuracy/AUC ni se hacen afirmaciones de precisión. Los controles son ausencia de reporte, no prueba negativa.
- **Rachas:** no existen en ERA5 diario; `wind` es media diaria.
- **`available_at` de la tabla de producción** (`fact_ambient_site_week`) sigue siendo provisional (`week_start + 7 d`); el backtest usa su propia tabla as-of con cortes por fuente.

## Decisión tomada

**No-go para alerta temprana v0.** El resultado se publica como negativo/inconcluyente: 0/3 eventos evaluables con alerta en 7–14 días. Se acepta el pivote a **monitor semanal/nowcast** y no se cambian umbrales a posteriori. Detalle en `reports/s4_decision.md` y `docs/protocolo_monitoreo.md`. Si en el futuro se quiere probar una v2 (p. ej. persistencia distinta), deberá definirse como hipótesis prospectiva separada, no como reescritura del protocolo v1.0.

**Comandos reproducibles (después de la ingesta 2011–2015):**

```bash
PYTHONPATH=src .venv/bin/python scripts/ingest_chl_api.py \
  --start 2011-01-01 --end 2015-12-31 \
  --out-dir data/processed/chl_4km_hist --workers 6
PYTHONPATH=src .venv/bin/python scripts/build_site_day_4km.py \
  --partitions-dir data/processed/chl_4km_hist \
  --start 2011-01-01 --end 2015-12-31 \
  --out data/processed/fact_site_day_4km_2011_2015.parquet
PYTHONPATH=src .venv/bin/python scripts/backtest_asof.py \
  --chl-history data/processed/fact_site_day_4km_2011_2015.parquet
```
