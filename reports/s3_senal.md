# S3 — Señal de clorofila y primeras anomalías (E3.1/E2.6)

**Fecha:** 15-dic-2026 · **Estado:** E3.1 inicial implementado; E2.6 con climatología propia; E3.4/E3.5 con figuras iniciales · **Datos:** `data/processed/` (no versionados) · **Depende de:** S2 CHL 300 m/4 km

> **Nota S5 (16-dic-2026):** la etiqueta “Reloncaví abr-2016” de las tablas de este informe es histórica; las fuentes primarias sitúan el evento en febrero–marzo de 2016. Ver `reports/event_catalog.md`.

## Qué se hizo

Se implementó el cálculo de anomalía robusta de clorofila con los datos que ya estaban ingestados, **sin esperar ERA5**:

1. Agregación de píxeles a sitio:
   - **4 km diario**: buffer cuadrado de ±0,05° (~5 km) alrededor de los 21 centros C4. Se guarda mediana, p90, máximo, cobertura y fracción >10/>20 mg/m³.
   - **300 m mensual**: los buffers ya vienen por centro; se agrega igual que el 4 km.
2. Climatología:
   - 4 km: mediana y MAD escalado en ventana de **±15 días** alrededor del día del año.
   - 300 m: mediana y MAD por **mes calendario** (resolución del producto).
   - **Leave-one-year-out**: para una observación de un año, la línea base excluye ese año. Para 2026 esto evita que el evento de octubre entre en su propia climatología.
3. Anomalía: `y = log10(CHL + 0.1)`, `z = (y - mediana) / max(1.4826·MAD, 0.25)`; `anom_ratio = CHL / p90_climatología`. Los `NaN` no se imputan.
4. Agregación semanal (4 km): mediana de `z` diario, p90, fracción de días con `z > 2`, días con dato y cobertura.

Script: `PYTHONPATH=src .venv/bin/python scripts/build_signal.py` (~28 s con los datos locales).
Módulos: `src/fan_risk/features/climatology.py` y `src/fan_risk/features/site_series.py`.

## Tablas generadas

| Tabla | Filas | Descripción |
|---|---:|---|
| `fact_site_day_4km.parquet` | 83.853 | 21 sitios × 3.993 días; serie diaria base. |
| `fact_anomaly_site_week.parquet` | 11.991 | Semanas por sitio; 10.268 con `z` no nulo. |
| `fact_anomaly_site_month.parquet` | 2.667 | 21 sitios × 127 meses; 2.415 con `z` no nulo. |
| `climatology_site_4km_daily.parquet` | 71.370 | Mediana/MAD/p90 por sitio × año × día del año. |
| `climatology_site_300m_month.parquet` | 2.415 | Mediana/MAD/p90 por sitio × año × mes. |

Las filas sin `z` son semanas/meses sin píxeles válidos o sin mínimo de observaciones en la línea base; **no se imputan ni se rellenan con cero**.

## Resultados iniciales en los meses de evento

Resumen en `reports/s3_eventos.csv`; valores por sitio en las tablas de anomalía.

| Evento | Rol | Sitios | `z` 300 m (mediana) | `z > 2` (300 m) | `z` semanal 4 km (máx. mediana por sitio) | Sitios con 4 km > 2 |
|---|---|---:|---:|---:|---:|---:|
| Reloncaví abr-2016 | caso | 3 | 1,91 | 1/3 | 1,52 | 0/3 |
| Reloncaví abr-2016 | control | 2 | -0,61 | 0/2 | 1,51 | 0/2 |
| Comau abr-2021 | caso | 5 | 1,50 | 1/5 | 0,73 | 0/5 |
| Comau abr-2021 | control | 2 | -1,01 | 0/2 | 0,23 | 0/2 |
| Magallanes oct-2026 | caso | 7 | 2,34 | 4/7 | 7,37 | 7/7 |
| Magallanes oct-2026 | control | 2 | -0,47 | 0/2 | 0,78 | 0/2 |

Lectura cauta:

- **Magallanes 2026** separa casos de controles tanto a 300 m como a 4 km; el 4 km muestra una señal semanal muy fuerte. Es el evento con mejor separación en esta primera corrida.
- **Comau 2021** a 300 m muestra todos los casos por encima de los controles, pero solo 1/5 supera `z > 2`; a 4 km la señal es débil. El caso 102082 queda con cobertura 8 % y su `z` es 2,11: no debe interpretarse sin mirar cobertura.
- **Reloncaví 2016** a 300 m es heterogéneo: dos casos altos (1,91 y 3,34) y uno negativo (-0,70); los controles quedan bajo cero. A 4 km no se separa. Esto es consistente con la limitación de resolución ya documentada, no una validación.
- Los controles son **ausencia de reporte**, no prueba negativa; n=2 por evento. Esta tabla no es el backtest: no hay métricas de recall/lead time todavía.

## Figuras de los casos (E3.4/E3.5 inicial)

Generadas con `scripts/case_figures.py` sobre las tablas de anomalía; también se pueden reproducir desde `notebooks/s3_casos.ipynb`.

![Comau 2021: 300 m vs 4 km](s3/comau_2021_senal.png)

![Reloncaví 2016: 300 m vs 4 km](s3/reloncavi_2016_senal.png)

En Comau el 300 m muestra la señal en abril-2021 y el 4 km se queda por debajo de `z = 2`; en Reloncaví el 300 m es heterogéneo y el 4 km no separa casos de controles. Las figuras incluyen controles (línea discontinua) y el mes de evento sombreado.

## Alcance de E2.6

Se generó una **climatología propia** sobre los años 2016–2026 con la base leave-one-year-out. No se descargó todavía el producto oficial `cmems_obs-oc_glo_bgc-plankton_my_l4-multi-climatology-4km_P1D_202311`; por eso E2.6 queda **parcial**: la línea base está disponible y reproducible, pero falta integrar el producto oficial y decidir si reemplaza esta climatología.

## Límites explícitos

- 4 km: producto gap-free; se retienen píxeles con `chl` finito (incluye interpolados `flags & 2`) y se excluye tierra (`flags & 1`). En la siguiente iteración conviene reportar la fracción interpolada y hacer sensibilidad.
- 300 m: 252 de 2.667 meses sin `z` por falta de línea base o de píxeles válidos. La cobertura mediana de los casos es ~32–35 %; hay meses con cobertura <10 %.
- Leave-one-year-out usa años posteriores para 2016/2021 (análisis retrospectivo). El backtest as-of de S4 usará solo años anteriores y modelará la latencia de cada producto.
- Este informe cubre la señal de clorofila (E3.1/E2.6) y no rehace el análisis de casos con física o ERA5. La física 0–20 m y ERA5 ya están integradas en `fact_ambient_site_week`, y el índice v0 se reporta en `reports/s3_indice.md`.
- Tests unitarios nuevos: `tests/test_climatology.py` (climatología circular, exclusión del año, ventana semanal, `NaN` sin base) y `tests/test_site_series.py` (buffer y no imputación). La suite pura queda en verde.

## Siguiente

1. **E3.4/E3.5**: revisar cobertura y los casos con `z` negativa; las figuras y el notebook ya están.
2. **E3.2**: backfill GLORYS/PHY (superficie y 20 m) y ERA5 completado; la tabla semanal está en `reports/s3_indice.md`.
3. **E3.3**: índice v0 con pesos YAML y contribución por variable implementado; próximo paso, backtest as-of (E4).
4. E2.6: integrar el producto oficial de climatología o documentar formalmente la climatología propia como baseline.
