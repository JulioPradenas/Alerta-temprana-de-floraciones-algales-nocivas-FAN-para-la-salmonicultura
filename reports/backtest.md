# S4 — Backtest as-of y decisión de señal (E4.1–E4.3)

**Fecha:** 16-dic-2026 · **Estado:** E4.1–E4.3 implementados y ejecutados. El resultado **no cumple** el criterio de éxito pre-registrado para el nivel Alerta; E4.4 (publicar protocolo v1.0) y E4.5 (modo sombra) quedan detenidos hasta la decisión go/no-go. **No es una validación prospectiva.**

## Qué se implementó

- `src/fan_risk/eval/asof.py`: reconstrue features semanales as-of; cada fila es una emisión del lunes `week_start`. Para cada fuente se usa el último día disponible (`week_start − latencia`) y una ventana móvil de 7 días. La climatología se recalcula con `only_prior_years=True` (solo años anteriores; no usa el año objetivo ni años futuros).
- `src/fan_risk/eval/metrics.py`: alerta con persistencia, evaluación por evento, lead time, carga fuera de eventos, comparación de reglas y barrido de umbrales/persistencia.
- `scripts/backtest_asof.py`: orquesta y escribe `data/processed/backtest_asof_site_week.parquet`, `reports/backtest_asof_eventos.csv`, `reports/backtest_asof_reglas.csv` y `reports/backtest_asof_sensibilidad.csv`.
- `config/asof_v0.yaml`: latencias y fechas de evento. Latencias: CHL 4 km MY **8 días**, ERA5T **5 días**, física **60 días** (supuesto conservador; ADR-04 no fija latencia de GLORYS y el dato más reciente descargado —2026-10-31— se obtuvo 46 días después). El CHL 300 m no entra al índice v0; queda fuera del as-of.
- Test de fuga en CI (`tests/test_asof.py`): alterar datos posteriores al corte no cambia los features de la emisión; `tests/test_climatology.py` verifica que el año objetivo y los futuros no entran en la línea base.

## Tabla as-of

**10.920 filas** = 21 sitios × 520 emisiones semanales (2017-01-02 → 2026-12-14). No hay emisiones en 2016 porque la climatología as-of no tiene años previos con los datos disponibles; es un límite, no un cero.

| Nivel | Filas |
|---|---:|
| `normal` | 7.860 |
| `sin_dato` | 1.636 |
| `vigilancia` | 1.298 |
| `alerta` | 126 |

`z_chl` está disponible en 9.334 site-semanas; 9.284 quedan evaluables para el índice (cobertura ≥ 0,15). Faltan `wind_z`/`ssrd_z` en 147 filas, `tp7d_z` en 231 y `stratification_z` en 1.211 (incluye los dos controles de Magallanes sin física).

## Eventos

Ventana primaria: alerta entre **7 y 14 días antes** de la fecha de evento. La fecha exacta se toma de SERNAPESCA para Comau (2-abr-2021) y Magallanes (9-oct-2026); para Reloncaví solo se documenta abril-2016 y se usa el 15-abr como referencia (`date_exact=false`).

| Evento | Fecha | Emisiones en ventana | Evaluable | Casos evaluables | Casos alertados | Lead time | Alerta en 0–30 d |
|---|---|---:|---|---:|---:|---:|---|
| Reloncaví 2016 | 2016-04-15 | 0 | no | 0 | 0 | — | no |
| Comau 2021 | 2021-04-02 | 1 | sí | 3 de 5 | 0 | — | no |
| Magallanes 2026 | 2026-10-09 | 1 | sí | 7 de 7 | 0 | — | **sí, 4 días antes** |

- **Reloncaví 2016:** no evaluable. El backtest as-of no tiene emisiones en 2016 y, con una climatología que solo usa años anteriores, la primera línea base aparece en 2017. Se necesitaría una climatología previa a 2016 (producto oficial o más historia) para evaluar este evento.
- **Comau 2021:** en la ventana de 7–14 días (emisión 2021-03-22, lead 11), 3 de 5 casos tienen dato y `z_chl` máximo 0,84; los otros 2 son `sin_dato` por cobertura 0. No hay alerta ni vigilancia. Los controles quedan normales. No hubo alerta en los 30 días previos.
- **Magallanes 2026:** en la ventana de 7–14 días (emisión 2026-09-28, lead 11), los 7 casos tienen `z_chl` entre 2,18 y 3,75 y `risk_level=vigilancia`; no es `alerta` porque solo hay una semana con `z_chl ≥ 2` y la regla exige dos consecutivas. Los controles quedan normales. La semana siguiente (emisión 2026-10-05) los 7 casos pasan a `alerta`, es decir, **4 días antes** del evento. La señal fuerte existía a 11 días, pero la persistencia de 2 semanas impidió que el nivel Alerta se emitiera dentro de la ventana primaria.

## Métricas

Con **2 eventos evaluables**, no se calculan AUC ni accuracy; se describen casos y rangos.

| Regla | Eventos evaluables | Eventos con señal | Recall | Site-semanas fuera de eventos | Señales fuera de eventos | Tasa fuera de eventos |
|---|---:|---:|---:|---:|---:|---:|
| Índice v0, `alerta` | 2 | 0 | 0,00 | 8.370 | 91 | 1,09 % |
| Baseline “solo clorofila”, `alerta` | 2 | 0 | 0,00 | 8.370 | 91 | 1,09 % |
| Índice v0, `vigilancia+alerta` | 2 | 1 | 0,50 | 8.370 | 1.208 | 14,43 % |
| Baseline CHL, señal (`z_chl ≥ 1`) | 2 | 1 | 0,50 | 8.370 | 963 | 11,51 % |
| Precursor viento baja | 2 | 1 | 0,50 | 8.370 | 369 | 4,41 % |
| Precursor radiación alta | 2 | 0 | 0,00 | 8.370 | 182 | 2,17 % |
| Precursor lluvia 7 d baja | 2 | 0 | 0,00 | 8.370 | 676 | 8,08 % |
| Precursor estratificación alta | 2 | 1 | 0,50 | 8.370 | 3.011 | 35,97 % |

Lectura:

- El nivel Alerta v0 **no detectó ninguno de los 2 eventos evaluables** en la ventana de 7–14 días (recall 0/2). El objetivo pre-registrado era ≥1–2 eventos con alerta ≥7 días antes; no se cumple.
- Magallanes tuvo una anomalía fuerte de CHL a 11 días, pero el nivel Alerta requiere persistencia de 2 semanas y solo se emitió a 4 días. Es una limitación de la regla, no un fallo de datos.
- El índice v0 no mejora al baseline solo-clorofila en Alerta: por construcción ambos son la misma regla. En señal (`vigilancia+alerta`) el recall es el mismo (0,50) con más carga (14,43 % vs 11,51 %). Los precursores individuales detectan eventos distintos (viento y estratificación en Magallanes/Comau) pero con cargas fuera de eventos que no justifican usarlos solos.
- La carga de alertas fuera de eventos (2017-2025) es 91/8.370 = 1,09 %; el total de alertas as-of es 126, con 35 en 2026. Hay alertas históricas en años sin evento (2017: 21; 2018: 18), lo que pide revisar la climatología/umbrales en una versión nueva, no ajustar a posteriori.
- Con `persistencia=1` el recall subiría a 0,50 (Magallanes) pero la tasa de alerta fuera de eventos a 4,54 % (z≥2); no se adopta: sería un cambio post hoc. Ver `reports/backtest_asof_sensibilidad.csv`.

## Semanas de emisión vs alertas (2026)

En la emisión 2026-09-28 los 7 casos de Magallanes tienen `vigilancia`; en 2026-10-05 los 7 pasan a `alerta`. No hay alerta en la ventana 7–14 días, pero la señal fuerte está a 11 días. Los controles de Magallanes (120008, 120054) son normales y no tienen física. El `z_chl` de Comau queda por debajo de 1 en los tres casos con dato.

## Límites

- **2016 no evaluable** con nuestra historia: sin climatología previa no se puede hacer as-of. Es la deuda que ahora sí bloquea: integrar climatología oficial o ampliar CHL antes de 2016.
- **Latencia física de 60 días**: supuesto no medido; no afecta el nivel Alerta (solo CHL), pero afecta vigilancia/precursores. Hay que medirla con el producto operacional o usar PHY para el período reciente.
- **Sin 300 m en el as-of**: el índice v0 no usa `z_chl_300m`; el producto mensual llega con ~2 meses y no es apto para alerta temprana. Es análisis retrospectivo (S7).
- **n = 2 eventos evaluables**: no se reporta accuracy/AUC ni se hacen afirmaciones de precisión. Los controles son ausencia de reporte, no prueba negativa.
- **Fecha de 2016**: solo se documenta abril-2016; la fecha de referencia es supuesta y el evento no es evaluable.
- **Rachas**: no existen en ERA5 diario; `wind` es media diaria.
- **`available_at` de la tabla de producción** (`fact_ambient_site_week`) sigue siendo provisional (`week_start + 7 d`); el backtest usa su propia tabla as-of con cortes por fuente.

## Decisión sugerida

**No-go para promover el índice v0 al modo sombra con la regla actual.** El resultado debe publicarse como negativo/inconcluyente: 0/2 eventos evaluables con alerta en 7–14 días y 2016 sin evaluar. Opciones, sin cambiar umbrales a posteriori:

1. Incorporar una climatología previa a 2016 para poder evaluar Reloncaví 2016 y ampliar la evidencia.
2. Si se quiere probar persistencia de 1 semana o precursores con otro peso, definir una **versión nueva** del protocolo/índice como hipótesis prospectiva (no reescribir el protocolo v1.0 después de ver el backtest).
3. Completar la medición de latencia de física y la integración de climatología oficial antes de la siguiente corrida.

**Comando reproducible:** `PYTHONPATH=src .venv/bin/python scripts/backtest_asof.py`
