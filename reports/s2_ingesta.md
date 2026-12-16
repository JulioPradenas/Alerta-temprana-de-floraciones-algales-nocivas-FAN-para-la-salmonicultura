# S2 — Ingesta CHL, física y ERA5 (E2.1–E2.5)

**Fecha:** 16-dic-2026 · **Estado:** 300 m y 4 km completos; GLORYS/PHY superficie + 20 m completos; ERA5 2016–2026 (respaldo Open-Meteo) · **Datos:** `data/processed/` (no versionados)

## Qué se ingirió

| Producto | Recorte | Partición | Muestra |
|---|---|---|---|
| MY 4 km diario (`..._P1D_202611`) | 40–56°S / 66–78°O | `year=/month=/day=/` | **2016-01-01…2026-12-06 completo** (3.993 particiones) |
| MY 300 m mensual (`..._P1M_202211`) | buffers ±0,05° de los 21 centros C4 | `year=/month=/centro=/` | **2016-04…2026-10 completo** (21 sitios × 127 meses) |
| NRT 4 km diario (`..._P1D_202311`) | 40–56°S / 66–78°O | `year=/month=/day=/` | **2026-12-13** |
| GLORYS12V1 (`..._my_0.083deg_P1D-m`) | 40–56°S / 66–78°O | `year=/month=/part-0.parquet` | **2016-01…2026-10 completo** (130 meses) |
| PHY operacional (`...anfc_0.083deg_P1D-m`) | 40–56°S / 66–78°O | `year=/month=/part-0.parquet` | **2024-11…2026-10 completo** (24 meses) |
| ERA5 diaria (`derived-...-daily-statistics`) y respaldo Open-Meteo (`models=era5`) | 40–56°S / 66–78°O y celdas C4 | `year=/month=/part-0.parquet` | **2016-01→2026-10: 130 meses** (129 Open-Meteo + piloto CDS 2021-04) |

Comandos:

```bash
PYTHONPATH=src python scripts/ingest_my.py 4km --start 2021-04-01 --end 2021-04-01
PYTHONPATH=src python scripts/ingest_my.py 300m --months 2016-04 2021-04 2026-10
PYTHONPATH=src python scripts/ingest_nrt.py --start 2026-12-13 --end 2026-12-13
PYTHONPATH=src .venv/bin/python scripts/ingest_chl_api.py --start 2016-01-01 --end 2026-12-06
PYTHONPATH=src .venv/bin/python scripts/ingest_fisica.py glorys --months 2021-04
PYTHONPATH=src .venv/bin/python scripts/ingest_fisica.py phy --months 2026-10
PYTHONPATH=src .venv/bin/python scripts/ingest_era5.py --months 2021-04
PYTHONPATH=src .venv/bin/python scripts/ingest_fisica.py glorys --months 2021-04 --depth 20m
PYTHONPATH=src .venv/bin/python scripts/ingest_era5_openmeteo.py
```

## Muestra 4 km diario (2021-04-01)

- **110.592 filas** (píxeles), **52.157 válidas**, `coverage_frac` **47,16 %**.
- `land_frac` 52,45 %; cobertura sobre agua **99,18 %**.
- `flags`: `0` = 25.665, `1` = 58.005 (LAND), `2` = 26.922 (INTERPOLATED).
- `chl` máximo 29,56 mg/m³; **0 valores finitos en tierra**; **0 infinitos**.
- Archivo de 454 KB. A este ritmo, 10 años de 4 km serían ~1,8 GB y varias horas de descarga.

## Muestra NRT 4 km diario (2026-12-13)

- **110.592 filas**, **52.133 válidas**, `coverage_frac` **47,14 %**.
- `land_frac` 52,45 %; cobertura sobre agua **99,14 %**.
- `flags`: `0` = 25.782, `1` = 58.005 (LAND), `2` = 26.805 (INTERPOLATED).
- `chl` máximo 18,57 mg/m³; 0 valores finitos en tierra; 0 infinitos.
- Archivo de 456 KB. La latencia del feed NRT ya se midió en C3 (1,96 días).

## Muestra 300 m mensual (meses de evento)

63 particiones (21 sitios × 3 meses), **20.466 filas**, **5.823 válidas** (28,45 % global).
`flags` solo `0`/`1`; **0 valores finitos en tierra**.

| Evento (mes) | Sitios | Filas | Válidas | coverage_frac | CHL máx |
|---|---:|---:|---:|---:|---:|
| Reloncaví 2016-04 | 5 | 1.620 | 503 | 31,05 % | 60,12 |
| Comau 2021-04 | 7 | 2.286 | 839 | 36,70 % | 77,58 |
| Magallanes 2026-10 | 9 | 2.916 | 941 | 32,27 % | 41,98 |

En los casos estrictos (sin controles): Reloncaví 42,49 %, Comau 30,71 %, Magallanes 32,54 %. La cobertura por buffer es más baja que la del recuadro C2 porque el buffer es ~5 km y queda muy cerca de la costa; se reporta para cada partición, no se imputa.

## Backfill 300 m completo (optimizado)

**2.667 particiones** = 21 sitios × 127 meses (2016-04…2026-10), **866.394 filas**,
**277.289 válidas** (cobertura 32,0 %; máximo 703,69 mg/m³). Las 2.667 particiones
pasan `validar_tabla_chl`.

Optimización aplicada a `ingest_my_300m`: se agrupa por evento (3 grupos), se
lee **una sola vez** la caja del evento para todo el rango temporal
(`caja.load()`) y se recortan los buffers de los sitios en memoria; antes se
releía el mismo chunk mes a mes y por sitio. La lectura de 127 meses de una
caja de evento tarda ~54 s; el proceso completo bajó de horas a minutos.

## Backfill 4 km — completo

`scripts/ingest_chl_api.py` descarga un NetCDF mensual del recorte regional
(versión `202611`) vía la API oficial de CMEMS y lo convierte a Parquet por día.

**Resultado:** **3.993 particiones** (2016-01-01 → 2026-12-06), **441.593.856 filas**,
**204.521.549 válidas** (cobertura 46,31 %; máximo 65,0 mg/m³), **1,7 GB**.
Todas pasan `validar_tabla_chl`.

**Restricción de actualización:** CMEMS avisó que la versión `202611` se está
actualizando y que los datos posteriores al 2026-06-18 pueden no estar al día.
Para esos meses hay que re-descargar la versión cuando termine la actualización.

**Historia previa para el backtest as-of (S4):** para poder evaluar
Reloncaví 2016 con una línea base que solo mire al pasado se ingirió además
4 km MY `2011-01-01→2015-12-31` (**1.826 días**, ≈**201,9 M filas-píxel**) en
`data/processed/chl_4km_hist/`. Se agregó a sitio-día con
`scripts/build_site_day_4km.py`: **38.346 filas**, 21 sitios, cobertura media
34,9 % (`fact_site_day_4km_2011_2015.parquet`). No reemplaza la serie de
producción 2016–2026; se usa solo como historia de la climatología as-of.

## E2.3 — GLORYS12V1 y PHY (superficie y 20 m completos)

- **GLORYS12V1** `cmems_mod_glo_phy_my_0.083deg_P1D-m` versión `202311`:
  **130 meses** (2016-01 → 2026-10), variables `thetao`, `so`, `uo`, `vo`,
  `mlotst` a ~0,49 m; `depth` excluido.
- **PHY operacional** `cmems_mod_glo_phy_*_anfc_0.083deg_P1D-m` versión
  `202406`: **24 meses** (2024-11 → 2026-10), con 4 descargas separadas
  (`thetao`, `so`, `cur`, `mlotst`).
- **Nivel 20 m:** se ingestó el nivel más cercano a 20 m (`--depth 20m`,
  subconjunto 21,5–21,7 m; nivel verificado 21,59882 m e idéntico en GLORYS y
  PHY) para los mismos meses: GLORYS 130 y PHY 24, en
  `phy_glorys_20m/` y `phy_anfc_20m/`.
- Ambos usan recorte 40–56°S / 66–78°O y Parquet mensual. La extracción por
  sitio (`scripts/build_physical.py`) usa el píxel oceánico válido más cercano
  dentro de 0,5° y calcula `thetao_20m`, `so_20m`, `stratification_dt` (ΔT
  0–20 m) y `stratification_drho` (Δdensidad potencial EOS-80) sin imputar.
  Resultado: **83.097 filas** (21 sitios × 3.957 días,
  2016-01-01→2026-10-31), **75.183 con física y estratificación (90,5 %)**;
  19/21 sitios con píxel dentro del radio. Los controles de Magallanes
  120008 y 120054 quedan sin física (píxel más cercano a ~0,78°, reportado en
  `physics_distance_deg`). La tabla final usa `source=glorys`; PHY operacional
  quedó como respaldo de fechas que GLORYS no cubriera.

## E2.4 — ERA5 diaria (2016-01 → 2026-10)

`scripts/ingest_era5.py` usa `derived-era5-single-levels-daily-statistics`:
`daily_mean` para `u10`/`v10`/`t2m` y `daily_sum` para `ssrd`/`tp`, con recorte
40–56°S / 66–78°O. El piloto oficial 2021-04 quedó completo: CDS devolvió un
ZIP con un NetCDF por variable y se escribió
`data/processed/era5/year=2021/month=04/part-0.parquet`: **95.550 filas**,
30 días, sin nulos en las cinco variables.

La cola del CDS aceptaba las peticiones pero tardaba horas en procesarlas
(el piloto esperó ~4 h para procesarse en 2 min); el backfill completo
2016–2026 son 66 peticiones y se habría ido a días. El script ya está
preparado para hacerlo en bloques de hasta 4 meses (límite de 2 peticiones en
cola por usuario/dataset y 400 unidades de coste; 4 meses de `daily_mean` =
363; un año completo se rechaza) y `--force` permite reemplazar meses.

Para no bloquear el índice, el resto de 2016-01→2026-10 se descargó del
espejo ERA5 de Open-Meteo (`models=era5`,
`scripts/ingest_era5_openmeteo.py`), que sirve el reanálisis ERA5 horario.
Se agregaron las **12 celdas ERA5 0,25°** únicas de los 21 centros a días UTC
completos: `u10`/`v10` medios, `t2m` medio, `ssrd` suma diaria (J/m²/día) y
`tp` suma diaria (m). Salida: **129 meses, 47.124 filas** (12 celdas × días;
0 días incompletos). Cada Parquet lleva `version=open-meteo-era5`; el piloto
2021-04 conserva `version=cds`.

Validación contra el piloto oficial en los 21 sitios (630 sitio-día):
viento corr 0,999997 (dif. máx. 0,020 m/s); `ssrd` corr 1,000000 (dif. máx.
11.104 J/m²/día ≈ 0,13 W/m² en la media); `tp` corr 0,996 (dif. máx.
5,2 mm/día); `t2m` corr 0,892 y dif. máx. **3,6 K** por el ajuste de elevación
de Open-Meteo, que se conserva solo como contexto (no es precursor).

Tablas derivadas (`scripts/build_atmosfera.py`): `fact_atmosfera_site_day`
con **83.097 filas** (21 sitios × 3.957 días, 2016-01-01→2026-10-31, 100 %
`available`, distancia máxima a la celda 0,131°) y
`fact_atmosfera_site_week` con **11.886 filas** (21 × 566 semanas). Las
anomalías `wind_z`, `ssrd_z`, `tp7d_z` se calculan con mediana/MAD por día del
año (ventana ±15 d, leave-one-year-out, `MIN_OBS_DOY=30`, sin log); no se
imputa.

## Calidad (E2.5)

`fan_risk.ingest.calidad.validar_tabla_chl` y `tests/test_calidad.py` verifican:

- sin nulos en `time`, coordenadas, `flags`, `dataset_id`, `version`, `downloaded_at` (y `centro` en 300 m);
- `flags` en 0..3, `chl` sin infinitos y finito en [0, 1000] mg/m³;
- **cero `chl` finito en píxeles con `flags & LAND`**;
- `coverage_frac`, `land_frac`, `coverage_water_frac`, conteos de flags y máximo de CHL como resumen;
- no se imputa ningún valor: los `NaN` se conservan.

Las 2.667 particiones de 300 m (y las muestras 4 km/NRT) pasan el validador y el
test de integración; la muestra 4 km de 2021-04-01 y la NRT de 2026-12-13 no
tienen `chl` finito en tierra ni infinitos.

## Límites explícitos

- **300 m completo:** 2.667 particiones (21 sitios × 127 meses). Se guarda en buffers C4, no el recorte regional completo (40× más denso).
- **4 km completo:** 3.993 particiones (2016-01-01 → 2026-12-06). CMEMS avisó que la versión `202611` se está actualizando: los datos posteriores al 2026-06-18 pueden no estar al día y habrá que re-descargarlos cuando termine. La muestra NRT 4 km es de 1 día.
- **NRT 300 m** no está ingestado.
- **GLORYS12V1/PHY:** superficie y 20 m completos (130 y 24 meses). El píxel más cercano deja sin física a 2 controles de Magallanes.
- **ERA5:** backfill 2016-01→2026-10 completo (130 particiones: 129 meses Open-Meteo + piloto CDS 2021-04) y tablas derivadas diaria/semanal. El producto oficial CDS queda pendiente de reemplazo (`scripts/ingest_era5.py --force`); no hay rachas (ERA5 diario es media) y T2m de Open-Meteo es solo contexto.
- **Climatología (E2.6) y assets Dagster reales** pendientes.
- `data/` no se versiona. Las particiones se regeneran con los comandos de arriba.

## Siguiente

1. Re-descargar 4 km posterior al 2026-06-18 cuando CMEMS cierre la actualización; ingestar NRT 300 m.
2. Reemplazar los meses Open-Meteo por CDS cuando la cola lo permita (`scripts/ingest_era5.py --force`).
3. E2.6 (climatología oficial), assets Dagster reales y tests de calidad formales de física/ERA5.
