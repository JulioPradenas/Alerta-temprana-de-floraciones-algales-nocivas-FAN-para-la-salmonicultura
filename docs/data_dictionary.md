# Diccionario de datos

Se actualiza en S1–S2 a medida que se crean las tablas. Las definiciones estables salen de las fuentes verificadas (`docs/fuentes.md`) y cada tabla implementada tiene su script de generación y su test.

## Estado de las tablas

| Tabla | Estado | Dónde vive |
|---|---|---|
| `dim_centro` | Implementada (S1, E1.1) | `data/processed/dim_centro.parquet`; `scripts/build_dimensions.py` |
| `dim_acs` | Implementada (S1, E1.1) | `data/processed/dim_acs.parquet`; `scripts/build_dimensions.py` |
| `dim_sitio_c4` | Implementada (S1, E1.4/C4) | `reports/spike/C4_sites.csv` |
| `fact_chl_4km_diario` | Completa: 3.993 particiones, 2016–2026 (S2, E2.1) | `data/processed/chl_4km/`; `scripts/ingest_chl_api.py` / `ingest_my.py` |
| `fact_chl_nrt_4km` | Implementada (S2, E2.2, piloto) | `data/processed/chl_nrt_4km/`; `scripts/ingest_nrt.py` |
| `fact_chl_300m_sitio` | Completa: 2.667 particiones, 127 meses (S2, E2.1) | `data/processed/chl_300m/`; `scripts/ingest_my.py` |
| `fact_physical_site_day` | Física GLORYS/PHY + estratificación 0–20 m (S3, E3.2) | `data/processed/fact_physical_site_day.parquet`; `scripts/build_physical.py` |
| `risk_site_week` | Índice v0 con CHL, física 20 m y ERA5 (S3, E3.3) | `data/processed/risk_site_week.parquet`; `scripts/build_index.py` |
| `backtest_asof_site_week` | Backtest as-of 2016–2026, climatología de años previos (S4, E4.1) | `data/processed/backtest_asof_site_week.parquet`; `scripts/backtest_asof.py` |
| `monitor_latest_site` | Último corte por sitio del monitor semanal (S4); desde 16-dic-2026 usa CHL NRT vivo con fallback MY | `data/processed/monitor_latest_site.parquet`; `scripts/build_monitor_dashboard.py`; `scripts/build_nrt_live_monitor.py` |
| `monitor_live_nrt_site_week` | Corte operativo NRT 4 km para las últimas emisiones (generado a partir de NH/historia MY) | `data/processed/monitor_live_nrt_site_week.parquet`; `scripts/build_nrt_live_monitor.py` |
| `fact_site_day_4km` | Implementada (S3, E3.1) | `data/processed/fact_site_day_4km.parquet`; `scripts/build_signal.py` |
| `fact_site_day_4km_2011_2015` | Historia 4 km por sitio para as-of (S4) | `data/processed/fact_site_day_4km_2011_2015.parquet`; `scripts/build_site_day_4km.py` |
| `fact_anomaly_site_week` | Implementada (S3, E3.1) | `data/processed/fact_anomaly_site_week.parquet`; `scripts/build_signal.py` |
| `fact_anomaly_site_month` | Implementada (S3, E3.1) | `data/processed/fact_anomaly_site_month.parquet`; `scripts/build_signal.py` |
| `climatology_site_4km_daily` | Implementada (S3/E2.6 parcial) | `data/processed/climatology_site_4km_daily.parquet`; `scripts/build_signal.py` |
| `climatology_site_300m_month` | Implementada (S3/E2.6 parcial) | `data/processed/climatology_site_300m_month.parquet`; `scripts/build_signal.py` |
| `phy_glorys` | Superficie y 20 m completos: 130 meses (S2/S3, E2.3) | `data/processed/phy_glorys/`, `phy_glorys_20m/`; `scripts/ingest_fisica.py` |
| `phy_anfc` | Superficie y 20 m completos: 24 meses (S2/S3, E2.3) | `data/processed/phy_anfc/`, `phy_anfc_20m/`; `scripts/ingest_fisica.py` |
| `era5_diario` | Backfill 2016–2026: respaldo Open-Meteo + piloto CDS 2021-04 (S2/S3) | `data/processed/era5/`; `scripts/ingest_era5.py`, `scripts/ingest_era5_openmeteo.py` |
| `fact_evento` | Definida; se implementa en S5 | — |
| `event_catalog` | S5: 3 eventos curados con citas y revisión humana (`revision_humana=true`) | `data/processed/event_catalog.parquet`; `reports/eventos/event_catalog.yaml`; `scripts/build_event_catalog.py` |
| `fact_atmosfera_site_day` | ERA5 diaria por sitio con `tp7d` y anomalías (S3, E3.2) | `data/processed/fact_atmosfera_site_day.parquet`; `scripts/build_atmosfera.py` |
| `fact_atmosfera_site_week` | Agregado semanal de ERA5 por sitio (S3, E3.2) | `data/processed/fact_atmosfera_site_week.parquet`; `scripts/build_atmosfera.py` |
| `fact_ambient_site_week` | CHL + física 20 m + ERA5 (S3, E3.2) | `data/processed/fact_ambient_site_week.parquet`; `scripts/build_ambient.py` |

## `dim_centro` — centros de cultivo

Fuente: cruce de las tres listas de la planilla FAN de SERNAPESCA (ver `reports/spike/C1.md`).
El universo son los 1.354 centros de la hoja `Centros de cultivo`; la ACS sale del voto entre esa hoja y
los dos bloques de `Hoja3`.

| Columna | Tipo | Descripción |
|---|---|---|
| `codigo_centro` | string | Código del centro según SERNAPESCA. Clave primaria. |
| `acs` | string | Área de Concesiones de Salmónidos (**84** valores distintos; ver nota). |
| `origen_acs` | string | Qué fuentes sostienen la etiqueta: `cc`, `b1`, `b2` o combinación con `+`. |
| `region` | string | Región administrativa (`X`, `XI`, `XII`). Nula en 8 centros que no están en `Hoja3`. |
| `macrozona` | string | Macrozona según la planilla. Coherente con `region` donde ambas existen. |
| `sitio_ancla` | bool | `true` si el centro es uno de los sitios de caso/control del catálogo. |

## `dim_acs` — áreas de concesiones

| Columna | Tipo | Descripción |
|---|---|---|
| `acs` | string | Clave primaria. **84 filas**. |
| `region` | string | Región administrativa. |
| `n_centros` | int | Número de centros en la ACS. |

### Nota sobre el conteo de ACS: 83 no es el número correcto

La hoja `Centros de cultivo` trae **82** etiquetas de ACS distintas (una de ellas es `SIN ACS`), y la
documentación previa hablaba de 83. El número real de áreas operativas es **84**, por dos motivos:

1. **`43` está desdoblada en `43A` y `43B`.** `Centros de cultivo` usa `43` para 8 centros; `Hoja3` los
   separa (4 y 4). Son áreas distintas y el evento de octubre de 2026 afectó a ambas, así que agregarlas
   ocultaría justo la distinción que importa.
2. **`58` no aparece en `Centros de cultivo`:** el centro `120123` figura como `SIN ACS`, pero ambos
   bloques de `Hoja3` le asignan `58`.

En sentido inverso, **`62` no existe en `Hoja3`**: sus 3 centros (`120099`, `120100`, `120105`) solo están
en `Centros de cultivo` y no tienen región. Se incluye en `dim_acs` con `region` nula y `n_centros = 3` (la suma de 84 ACS sigue siendo 1.354), pero queda marcada para revisión manual antes de usarla como unidad geográfica.

**Ninguna hoja por sí sola cubre las 1.354 filas.** Cualquier conteo que se publique debe salir de
`reports/spike/C1_crosswalk.parquet`, no de un `value_counts` sobre la hoja cruda.

## `dim_sitio_c4` — catálogo de sitios de caso y control

Evidencia C4 (`reports/spike/C4_sites.csv`); une los centros con la ACS, coordenadas y fuentes. Una fila por centro × evento, con `rol` `caso` o `control`. En total 21 filas: 3+2 en Reloncaví, 5+2 en Comau y 7+2 en Magallanes.

| Columna | Tipo | Nulos | Descripción |
|---|---|---|---|
| `evento` | string | no | `reloncavi_2016`, `comau_2021` o `magallanes_2026`. |
| `rol` | string | no | `caso` (ACS afectada) o `control` (ACS vecina no nombrada en la fuente del evento). |
| `centro` | string | no | Código de centro SERNAPESCA/SUBPESCA. |
| `acs` | string | no | ACS del centro; coincide con `acs_final` de C1 para los 21 centros. |
| `nombre_sitio` | string | no | Topónimo de la concesión (SUBPESCA). |
| `comuna` | string | no | Comuna de la concesión (SUBPESCA). |
| `titular` | string | no | Titular actual en SUBPESCA; contexto, no parte de la definición del caso. |
| `lat`, `lon` | float | no | Centroide de la concesión en WGS84; no es punto de navegación. |
| `fuente_centro_acs` | string | no | Planilla FAN + crosswalk C1. |
| `fuente_evento` | string | no | Noticia/paper que define la ACS afectada. |
| `fuente_control` | string | sí | Solo para controles: por qué se eligió la ACS vecina (ausencia de reporte, no prueba negativa). |
| `fuente_ubicacion` | string | no | MapServer de SUBPESCA consultado. |
| `nota` | string | sí | Limitaciones de la fila (p. ej. centro representativo de una ACS). |

## `fact_chl_4km_diario` — CHL 4 km diario (S2, E2.1)

Producto MY `..._plankton_my_l4-gapfree-multi-4km_P1D_202611`, recortado a
40–56°S / 66–78°O. Una fila por píxel × día; partición
`year=/month=/day=/part-0.parquet`. En la muestra 2021-04-01: 110.592 filas,
58.435 válidas, 58.005 de tierra sin `chl`.

| Columna | Tipo | Nulos | Descripción |
|---|---|---|---|
| `time` | datetime | no | Fecha del paso diario (UTC). |
| `latitude`, `longitude` | float | no | Centro del píxel en WGS84. |
| `chl` | float | sí | Clorofila en mg/m³; `NaN` si no hay observación. |
| `chl_uncertainty` | float | sí | Incertidumbre del producto; no se imputa. |
| `flags` | int8 | no | Bits: `1` = LAND, `2` = INTERPOLATED. |
| `dataset_id` | string | no | Dataset + versión resuelta por STAC. |
| `version` | string | no | `202611` para el MY 4 km. |
| `downloaded_at` | string | no | Instante UTC de la ingesta. |

## `fact_chl_nrt_4km` — CHL NRT 4 km diario (S2, E2.2, piloto)

Mismo esquema y recorte regional que `fact_chl_4km_diario`, pero del producto
NRT `OCEANCOLOUR_GLO_BGC_L4_NRT_009_102`,
`cmems_obs-oc_glo_bgc-plankton_nrt_l4-gapfree-multi-4km_P1D_202311`. Versión
`202311`; partición `year=/month=/day=/part-0.parquet`. Es el feed del modo
sombra (C3); por ahora hay una muestra de un día, no la serie completa.

## `fact_chl_300m_sitio` — CHL 300 m mensual en buffers de sitios (S2, E2.1)

Producto MY `..._plankton_my_l4-olci-300m_P1M_202211`, buffer cuadrado de
±0,05° (~5 km) alrededor de cada centro C4. Una fila por píxel × mes × sitio;
partición `year=/month=/centro=/part-0.parquet`. En la muestra 2021-04,
centro 100124: 324 filas, 154 válidas.

| Columna | Tipo | Nulos | Descripción |
|---|---|---|---|
| `time` | datetime | no | Primer día del mes del paso mensual. |
| `latitude`, `longitude` | float | no | Centro del píxel en WGS84. |
| `chl` | float | sí | Clorofila en mg/m³; `NaN` si no hay observación. |
| `chl_uncertainty` | float | sí | Incertidumbre del producto. |
| `flags` | int8 | no | Bit `1` = LAND (el 300 m no trae INTERPOLATED). |
| `dataset_id` | string | no | Dataset + versión (`202211`, fijada en C2). |
| `version` | string | no | `202211`. |
| `downloaded_at` | string | no | Instante UTC de la ingesta. |
| `centro` | string | no | Código del centro C4; una partición tiene un solo centro. |

**Regla de calidad (E2.5):** `fan_risk.ingest.calidad.validar_tabla_chl`
rechaza nulos en coordenadas/metadatos, `chl` infinito o fuera de [0, 1000],
flags fuera de 0..3 y `chl` finito en píxeles de tierra. No se imputa ningún
valor: `NaN` se conserva y se reporta `coverage_frac`.

## `phy_glorys` y `phy_anfc` — física diaria GLORYS12V1 / PHY (S2, E2.3)

`phy_glorys` usa `cmems_mod_glo_phy_my_0.083deg_P1D-m` (versión `202311`,
GLORYS12V1); `phy_anfc` usa los datasets operacionales `202406` de
`GLOBAL_ANALYSISFORECAST_PHY_001_024`. Se pide superficie a 0,5 m de
profundidad y se descarta la dimensión `depth` al pasar a Parquet; recorte
40–56°S / 66–78°O; partición `year=/month=/part-0.parquet`. Los pilotos
cargaron 2021-04 (GLORYS) y 2026-10 (PHY).

| Columna | Tipo | Descripción |
|---|---|---|
| `time` | datetime | Día del paso diario. |
| `latitude`, `longitude` | float | Grilla 1/12° del producto. |
| `thetao` | float | Temperatura potencial superficial (°C). |
| `so` | float | Salinidad práctica superficial (1e-3). |
| `uo`, `vo` | float | Componentes de corriente superficial (m/s). |
| `mlotst` | float | Profundidad de la capa de mezcla (m). |
| `asset` | string | `GLOBAL_MULTIYEAR_PHY_001_030` o `GLOBAL_ANALYSISFORECAST_PHY_001_024`. |
| `version` | string | Versión del dataset. |
| `downloaded_at` | string | Instante UTC de la descarga. |

## `era5_diario` — ERA5 diaria (S2, E2.4)

Dataset `derived-era5-single-levels-daily-statistics`: `daily_mean` para
`u10`/`v10`/`t2m` y `daily_sum` para `ssrd`/`tp`; recorte 40–56°S / 66–78°O;
partición `year=/month=/part-0.parquet`. La cola del CDS puede demorar; el
script `scripts/ingest_era5.py` escribe el Parquet cuando termina la petición.

| Columna | Tipo | Descripción |
|---|---|---|
| `time` | datetime | Día (UTC). |
| `latitude`, `longitude` | float | Grilla 0,25°. |
| `u10`, `v10` | float | Viento a 10 m, componentes (m/s). |
| `t2m` | float | Temperatura a 2 m (K). |
| `ssrd` | float | Radiación solar superficial acumulada (J/m²); `daily_sum`. |
| `tp` | float | Precipitación total acumulada (m); `daily_sum`. |
| `asset`, `version`, `downloaded_at` | string | Trazabilidad (`ERA5`, `cds`, timestamp). |

## Umbrales de nocividad (referencia para el índice)

Fuente: hoja `Listado microalgas`, con respaldo en Res. Ex. N° 2198 y N° 6073 (2018). **Son umbrales de declaración de contingencia, no de mortalidad** (ver ADR-08).

| Columna | Tipo | Descripción |
|---|---|---|
| `taxon` | string | Especie o género. |
| `limite_cel_ml` | float | Límite referencial en células/mL. |
| `mecanismo` | string | `ictiotoxica` o `danio_branquial`. |
| `definicion` | string | Siempre `nocividad_referencial`. |

## `fact_anomaly_site_week` y `fact_anomaly_site_month` — anomalías CHL (S3, E3.1)

La anomalía se calcula sobre `y = log10(CHL + 0.1)` contra una climatología de mediana y MAD escalado (`1.4826 * MAD`), con piso de dispersión `0.25`. La climatología es leave-one-year-out: para una observación de un año se excluye ese año de su línea base. El 4 km usa ventana de ±15 días y se agrega a semanas; el 300 m es mensual y usa el mes calendario.

| Columna | Tipo | Descripción |
|---|---|---|
| `site_key` | string | Código del centro C4. |
| `week_start` / `month_start` | date | Inicio de semana (lunes) o del mes. |
| `chl_median` | float | Mediana de CHL en el buffer del sitio. |
| `z` / `z_median` | float | Anomalía robusta; en semanal es la mediana de los `z` diarios. |
| `z_p90`, `frac_z_gt2` | float | En semanal: p90 de `z` diario y fracción de días con `z > 2`. |
| `anom_ratio` | float | `chl_median / p90` de la climatología (solo mensual). |
| `coverage_frac`, `land_frac` | float | Cobertura y fracción de tierra del buffer. |
| `n_valid_pixels`, `n_days`, `n_valid_days` | int | Conteos de píxeles/días; no se imputan valores. |
| `evento`, `rol`, `acs` | string | Metadatos del catálogo C4. |

## `fact_site_day_4km` — serie diaria por sitio (S3, E3.1)

Una fila por sitio × día (83.853 filas). Columnas `site_key`, `date`, `evento`, `rol`, `acs`, `lat`, `lon`, `n_total_pixels`, `n_valid_pixels`, `n_land_pixels`, `coverage_frac`, `land_frac`, `chl_median`, `chl_p90`, `chl_max`, `frac_gt10`, `frac_gt20`, `log_chl`. Es la entrada de la climatología y del resumen semanal; `log_chl` es `NaN` si no hay píxeles válidos.

Para el backtest as-of se construyó aparte la historia `2011-01-01→2015-12-31` con el mismo esquema: `fact_site_day_4km_2011_2015.parquet` (38.346 filas, 21 sitios; `scripts/build_site_day_4km.py`). No sustituye la tabla de producción; solo aporta la línea base previa a 2016.

## `climatology_site_4km_daily` y `climatology_site_300m_month` — líneas base (S3/E2.6)

Columnas `site_key`, `year`, `doy`/`month`, `center` (mediana), `scale` (`1.4826 * MAD`), `p90` y `n_obs`. Si `n_obs` es menor que el mínimo (10 diario / 3 mensual), `center`, `scale` y `p90` quedan en `NaN`. El producto oficial de climatología de CMEMS todavía no está integrado; estas tablas son la base propia de esta corrida.

## `fact_physical_site_day` — física por sitio (S3, E3.2)

Una fila por sitio × día. Se usa el píxel oceánico válido más cercano dentro de 0,5° en cada nivel; si no existe, los valores quedan `NaN` y las banderas de disponibilidad en `False`. GLORYS es la base histórica; PHY solo cubre fechas que GLORYS no tiene para el sitio (se deduplica por `site_key`/`date` con prioridad GLORYS).

| Columna | Descripción |
|---|---|
| `site_key`, `date`, `source` | Identidad, fecha y producto (`glorys` o `phy`). |
| `sst`, `sal`, `mld`, `uo`, `vo`, `current_speed` | Superficie (nivel 0,5 m): temperatura, salinidad, MLD, corrientes y rapidez. |
| `thetao_20m`, `so_20m` | Temperatura y salinidad al nivel más cercano a 20 m (≈21,6 m en GLORYS/PHY). |
| `stratification_dt` | `sst - thetao_20m`, diferencia de temperatura 0–20 m (°C). |
| `stratification_drho` | Densidad potencial al 20 m menos densidad superficial, EOS-80 (kg/m³); positivo = columna estable. |
| `stratification_available` | `True` si hay ambas capas finitas en la fecha. |
| `physics_distance_deg`, `physics_distance_20m_deg` | Distancia al píxel de superficie y al de 20 m, para auditar el desajuste espacial. |
| `available` | `True` si hay SST superficial finita. |

Las columnas de estratificación no se imputan: si falta una capa, quedan `NaN` y `stratification_available=False`. `add_stratification_z` añade `stratification_z` (z diario de `stratification_drho` con mediana/MAD por día del año, ventana ±15 d, leave-one-year-out, mínimo 30 observaciones, sin log). Corrida final (16-dic-2026): **83.097 filas** (21 sitios × 3.957 días), **75.183 con física y estratificación (90,5 %)** y 19/21 sitios con píxel dentro de 0,5° (120008 y 120054 sin física).

## `risk_site_week` — índice v0 (S3, E3.3)

La configuración vive en `config/index_v0.yaml`. Por sitio × semana devuelve `risk_level` (`alerta`, `vigilancia`, `normal`, `sin_dato`), `persistencia_chl`, `precursores_fuertes`, `score` y `explicacion` (JSON con valor, umbral, peso, contribución y disponibilidad de cada variable). `z_chl` es la anomalía de CHL y `coverage_frac` la cobertura de la fuente; los precursores son `wind_z`, `ssrd_z`, `tp7d_z` y `stratification_z`. La ausencia de un precursor no se interpreta como ausencia de riesgo.

## `fact_evento` — catálogo de eventos

Columnas definidas en ADR-06 y PLAN.md §7.5.

| Columna | Tipo | Nulos | Descripción |
|---|---|---|---|
| `event_id` | string | no | Identificador estable. |
| `taxon` | string | sí | Especie o género. |
| `tipo` | string | no | `bloom`, `mortalidad` o `declaracion`. |
| `fecha_inicio`, `fecha_fin` | date | sí | Fechas del evento. |
| `fecha_reporte` | date | sí | Fecha de la nota/fuente; añadida en la ampliación histórica. |
| `region`, `comuna`, `acs`, `centros` | string | sí | Localización. |
| `toneladas` | float | sí | Cifra de toneladas. |
| `definicion_toneladas` | string | sí | `retiradas`, `mortalidad_estimada` o `biomasa_afectada`. |
| `celulas_max` | float | sí | Máximo de células/mL. |
| `umbral_referencia` | float | sí | Umbral oficial contra el que se compara. |
| `fuente_url` | string | no | URL de la fuente. |
| `cita_verbatim` | string | no | Texto textual que respalda los campos. Sin esto, los campos son `null`. |
| `confianza` | string | no | `alta`, `media` o `baja`. |
| `revision_humana` | bool | no | `true` en todo el catálogo publicado. |

## `event_catalog` — catálogo de eventos curado y auditable (S5)

Implementación S5 del catálogo con evidencia. `reports/eventos/corpus.yaml`
contiene 49 fragmentos de 16 fuentes primarias; `reports/eventos/event_catalog.yaml`
contiene 10 eventos (10 revisados) con el esquema de ADR-06 más `citas` (campo → fragmento y
texto citado), `fuente_url` como lista y `precision_fecha`. El Parquet tiene los
campos escalares y las listas/diccionarios como JSON (`acs_json`,
`centros_json`, `fuente_url_json`, `citas_json`) más `fragment_ids`.

- **Estado:** revisión documental de las 7 fichas nuevas y revisión humana confirmada
  el 16-dic-2026; `revision_humana=true` en las 10 filas (ver
  `reports/eventos/revision_ampliacion.md`). Se corrigieron dos grafías de taxón. La
  extracción LLM se ejecutó sobre un golden set de 20 fragmentos
  (F1=1,00 por campo, 0 campos sin respaldo); ver `reports/llm_eval.md`.
- **Validación:** `scripts/build_event_catalog.py` y
  `tests/test_event_catalog.py` exigen ≥20 fragmentos, una cita para cada campo
  con valor y que la cita sea un subtexto del fragmento.
- **Campos nulos:** donde la fuente no informa (p. ej. `comuna`, `fecha_fin` de
  Comau) quedan `null`; no se infieren.
- **Fecha de Reloncaví 2016:** el catálogo la fija en febrero–marzo
  (verano austral) según Mardones 2021 y León-Muñoz 2018; la etiqueta histórica
  “abril-2016” de C2/C4/S3 se conserva con nota.

## Evaluación histórica ampliada — salidas (16-dic-2026)

`reports/evaluacion_ampliada/resultados.md` documenta la evaluación pre-registrada de 6 eventos nuevos (9 de mortalidad con los originales). Las tablas versionadas son: `eventos.csv` (una fila por evento: cohorte, evaluabilidad, alerta, lead, conteos de casos/controles y z máximo), `reglas.csv` (recall por regla y cohorte), `carga.csv` (sitio-semanas evaluables y alertas por ámbito), `carga_acs.csv` (lectura ACS-semana), `sensibilidad.csv` (rejilla z×persistencia), `sitios_evento.csv` (emparejamiento evento→sitio con roles) y `manifiesto.json` (hashes de protocolo, config y features, fecha de ejecución). La regla primaria es la misma del índice v0 (`z_chl ≥ 2` dos semanas consecutivas, cobertura ≥ 0,15) y solo usa CHL 4 km MY; no incluye precursores. El protocolo congelado está en `docs/protocolo_evaluacion_ampliada.md` y su hash en `.sha256`.

## `fact_atmosfera_site_day` y `fact_atmosfera_site_week` — ERA5 por sitio (S3, E3.2)

Se generan con `scripts/build_atmosfera.py` a partir de los Parquet mensuales de ERA5 (`derived-era5-single-levels-daily-statistics`, 0,25°). Para cada centro C4 se toma la celda de rejilla más cercana (distancia local corregida por `cos(lat)`), se reporta `era5_distance_deg` y se acepta si queda dentro de 0,5°; si no, las variables quedan `NaN` y `available=False`. **No se imputa.**

ERA5 aquí es **media diaria**, no máxima: `wind` es `hypot(u10, v10)` y **no se calculan rachas** (limitación respecto a `PLAN.md` §7.2).

**Procedencia del backfill 2016–2026:** la cola del CDS aceptaba las peticiones pero tardaba horas en procesarlas (66 peticiones para 2016–2026), por lo que el backfill se completó con el espejo ERA5 de la API de archivo histórico de Open-Meteo (`models=era5`, `version=open-meteo-era5`). Se conservó el piloto oficial CDS de 2021-04. La equivalencia se validó contra ese piloto en los 21 sitios: viento con correlación 0,999997 y diferencia máxima de 0,020 m/s; radiación y lluvia casi idénticas (máximas diferencias diarias ~0,13 W/m² y ~5 mm). **T2m puede diferir hasta ~3,6 K** por el ajuste de elevación de Open-Meteo; se conserva solo como contexto y no se usa en el índice. Los meses de Open-Meteo guardan solo las **12 celdas ERA5 0,25°** únicas de los 21 centros, no la rejilla regional completa (65×49 celdas). `scripts/ingest_era5.py --force` permite reemplazarlos por el producto oficial cuando la cola del CDS esté disponible.

| Columna | Descripción |
|---|---|
| `site_key`, `date` | Identidad del sitio y fecha diaria. |
| `wind` | Intensidad del viento a 10 m (m/s), media diaria. |
| `ssrd` | Radiación solar superficial diaria (J/m²/día); en la tabla semanal se convierte a W/m². |
| `tp`, `tp7d` | Precipitación diaria (m) y suma móvil de 7 días (`NaN` si falta algún día; no puentea huecos). |
| `t2m` | Temperatura a 2 m (K), contexto. |
| `available`, `era5_distance_deg` | Celda aceptada y distancia al centro. |
| `wind_z`, `ssrd_z`, `tp7d_z` | Anomalías robustas por día del año (mismo estimador que CHL, sin log, ventana ±15 d, leave-one-year-out, mínimo 30 observaciones). |

La tabla semanal agrega por semana lunes–domingo: `wind`, `ssrd` (W/m²) y `t2m` por mediana de días finitos; `tp7d` por suma de los 7 días (solo con 7 días); `era5_available` (fracción de días con dato), `era5_n_days`, `era5_distance_deg` (media) y las `*_z` como mediana de los z diarios. El backfill ERA5 se hace en bloques de hasta 4 meses por petición CDS (límite de la cola del usuario); cada mes se escribe como `year=/month=/part-0.parquet` y el script salta meses ya presentes.

## `fact_ambient_site_week` — tabla semanal (S3, E3.2)

Una fila por sitio × semana. Se genera con `scripts/build_ambient.py`.

| Columna | Descripción |
|---|---|
| `site_key`, `evento`, `rol`, `acs` | Identidad y metadatos del catálogo C4. |
| `week_start`, `month_start` | Lunes de la semana y mes calendario. |
| `z_chl`, `chl_4km`, `coverage_frac`, `z_p90`, `frac_z_gt2` | Anomalía y estadísticos semanales de CHL 4 km. |
| `z_chl_300m`, `chl_300m`, `coverage_300m`, `anom_ratio_300m` | Anomalía mensual 300 m asignada al mes de la semana. |
| `sst`, `sal`, `mld`, `uo`, `vo`, `current_speed` | Mediana semanal de física GLORYS (píxel oceánico más cercano). |
| `thetao_20m`, `so_20m`, `stratification_dt`, `stratification_drho`, `stratification_available`, `physics_distance_20m_deg` | Mediana semanal de la física 0–20 m y bandera/fracción de disponibilidad. |
| `stratification_z` | Mediana semanal del z diario de `stratification_drho` (Δdensidad EOS-80 0–20 m). |
| `wind`, `ssrd`, `tp7d`, `wind_z`, `ssrd_z`, `tp7d_z` | ERA5 semanal (viento m/s, radiación W/m², lluvia 7 d en m) y sus anomalías. |
| `era5_distance_deg`, `era5_available`, `era5_n_days` | Distancia media a la celda ERA5, fracción de días con dato y días de la semana. |
| `physics_distance_deg`, `physics_available`, `physics_n_days` | Distancia al píxel superficial, fracción de días con dato y días de la semana. |
| `available_at` | Cierre de semana (`week_start + 7 d`); sigue siendo provisional en esta tabla de producción. El backtest as-of usa su propia tabla con cortes por fuente (`backtest_asof_site_week`). |

`risk_level` y `explicacion` no viven en esta tabla: se agregaron en `risk_site_week` por `scripts/build_index.py`. Los valores ausentes de ERA5, estratificación o CHL se conservan en `NaN`; no se imputan.

Corrida final (16-dic-2026): 11.991 filas (21 sitios × 571 semanas); física 0–20 m en 10.754 filas (566 semanas × 19 sitios) y ERA5 en 11.886 (566 × 21).

## `backtest_asof_site_week` — emisiones semanales as-of (S4, E4.1)

Una fila por sitio × emisión semanal del lunes `week_start`. Se construye con `scripts/backtest_asof.py` y `config/asof_v0.yaml`; no reutiliza los `z` retrospectivos (leave-one-year-out) de S3. Cada fuente usa una ventana móvil de 7 días que termina en `week_start − latencia`: CHL 4 km MY 8 días, ERA5T 5 días y física 60 días (supuesto conservador documentado en el YAML). La climatología usa **solo años anteriores** al año del valor. Con la historia CHL 4 km 2011–2015 (`--chl-history ...`) 2016 tiene línea base; sin esa historia, `z_chl` de 2016 queda `NaN`. ERA5 y física no tienen historia anterior a 2016, así que sus `z` de 2016 también son `NaN`. El CHL 300 m no se incluye porque el índice v0 no lo usa y su latencia mensual no permite alerta temprana.

| Columna | Descripción |
|---|---|
| `site_key`, `evento`, `rol`, `acs` | Identidad y metadatos del catálogo C4. |
| `week_start` | Fecha de emisión (lunes); `available_at = week_start`. |
| `cutoff_chl_4km`, `cutoff_era5`, `cutoff_physical` | Último día válido usado por cada fuente (`week_start − latencia`). |
| `z_chl`, `z_p90`, `frac_z_gt2`, `chl_median`, `coverage_frac`, `n_days`, `n_valid_days` | Features semanales de CHL 4 km (misma definición que S3 pero ventana as-of). |
| `wind`, `ssrd`, `tp7d`, `t2m`, `wind_z`, `ssrd_z`, `tp7d_z`, `era5_available`, `era5_n_days`, `era5_distance_deg` | Features ERA5 as-of; `ssrd` en W/m² y `tp7d` en m. |
| `stratification_drho`, `stratification_z`, `stratification_available`, `physics_distance_20m_deg`, `physics_n_days` | Features de física 0–20 m as-of. |
| `persistencia_chl`, `precursores_fuertes`, `score`, `risk_level`, `explicacion` | Salida de `add_risk_index` con `config/index_v0.yaml`. |

Resultados de la corrida del 16-dic-2026 con la historia 2011–2015: 12.012 filas (21 sitios × 572 emisiones, 2016-01-04→2026-12-14); 8.607 `normal`, 1.412 `vigilancia`, 213 `alerta` y 1.780 `sin_dato`. La evaluación de eventos está en `reports/backtest.md`; los CSV de eventos, reglas y sensibilidad se generan junto con la tabla. No se imputan valores.

## `monitor_latest_site` — último corte del monitor semanal (pivote S4)

Una fila por centro C4 en la última emisión as-of del monitor. Se genera con
`scripts/build_monitor_dashboard.py` a partir de `backtest_asof_site_week` y del
catálogo C4. Es un **nowcast/monitoreo**, no una alerta temprana validada: la
columna `estado` (`sin_dato`, `sin_anomalia`, `anomalia_moderada`,
`anomalia_fuerte`, `anomalia_fuerte_sostenida`) es descriptiva y no usa el
nombre `alerta`.

| Columna | Descripción |
|---|---|
| `site_key`, `evento`, `rol`, `acs`, `lat`, `lon` | Identidad y coordenadas del centro C4. |
| `week_start` | Fecha de emisión as-of del corte. |
| `estado`, `estado_label` | Categoría descriptiva del monitor (ver arriba) y su etiqueta. |
| `z_chl`, `coverage_frac`, `persistencia_chl` | Anomalía, cobertura y semanas consecutivas con `z_chl ≥ 2`. |
| `cutoff_chl_4km`, `cutoff_era5`, `cutoff_physical` | Ventana de corte usada por cada fuente. |
| `wind_z`, `ssrd_z`, `tp7d_z`, `stratification_z` | Contexto as-of; quedan `NaN` si no hay ventana o historia. |

El dashboard (`reports/dashboard/index.html`) y el boletín (`reports/monitor_semanal.md`) se generan con el mismo script. El corte vivo usa CHL 4 km NRT (latencia medida ~1,96 días) cuando `data/processed/monitor_live_nrt_site_week.parquet` existe; el backtest histórico y las series de casos usan MY. El resultado negativo de factibilidad está en `reports/backtest.md` y la decisión de pivote en `reports/s4_decision.md`.

## `monitor_live_nrt_site_week` — corte operativo NRT (16-dic-2026)

Filas de las últimas 3 emisiones semanales calculadas con CHL 4 km NRT para el tramo
NRT y MY histórico para la climatología. El corte más reciente se usa para el estado
vivo del monitor; `source_chl=nrt_4km`. Incluye `source_chl`, `cutoff_chl_4km`,
`z_chl`, `coverage_frac`, `persistencia_chl`, y el contexto ERA5/física tomado del
último as-of MY. `scripts/build_nrt_live_monitor.py`; si el archivo no existe, el
dashboard cae a MY. No es una validación prospectiva.

## `monitor_weekly_manifest.json` — manifiesto de ejecución semanal (S6)

Lo escribe `scripts/update_monitor_weekly.py` después de regenerar y validar el monitor.
Incluye `generated_at`, `emision`, `protocol_version`, `protocol_sha256`, `chl_source`, el diccionario
`checks` (hash/disclaimer/metodología/ACS) y `artifacts` con ruta y SHA-256 del dashboard,
boletín y último corte. El manifiesto es evidencia de qué protocolo y qué artefactos se
publicaron juntos; no demuestra por sí solo que los datos subyacentes sean recientes.

## `prospective-log-2026-27.csv` — registro prospectivo 2026–27

Una fila por centro C4 y emisión semanal desde 2026-12-21. Columnas: `emision`,
`cutoff_chl_4km`, `site_key`, `evento`, `rol`, `acs`, `estado`, `z_chl`,
`coverage_frac`, `persistencia_chl`, `source_chl`, `protocol_sha256`, `recorded_at`.
Se guarda como asset del release de datos `monitor-data-v1` y se publica en Pages; el
reporte derivado es `reports/prospective/estado.md`. No es una serie de alerta
temprana; las etiquetas oficiales revisadas se registran en
`reports/prospective/eventos_oficiales.csv`.
