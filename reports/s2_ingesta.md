# S2 — Ingesta CHL, física y ERA5 (E2.1–E2.5)

**Fecha:** 15-dic-2026 · **Estado:** 300 m y 4 km completos; GLORYS/PHY piloto; ERA5 en cola · **Datos:** `data/processed/` (no versionados)

## Qué se ingirió

| Producto | Recorte | Partición | Muestra |
|---|---|---|---|
| MY 4 km diario (`..._P1D_202611`) | 40–56°S / 66–78°O | `year=/month=/day=/` | **2016-01-01…2026-12-06 completo** (3.993 particiones) |
| MY 300 m mensual (`..._P1M_202211`) | buffers ±0,05° de los 21 centros C4 | `year=/month=/centro=/` | **2016-04…2026-10 completo** (21 sitios × 127 meses) |
| NRT 4 km diario (`..._P1D_202311`) | 40–56°S / 66–78°O | `year=/month=/day=/` | **2026-12-13** |
| GLORYS12V1 (`..._my_0.083deg_P1D-m`) | 40–56°S / 66–78°O | `year=/month=/part-0.parquet` | **2016-01…2026-10 completo** (130 meses) |
| PHY operacional (`...anfc_0.083deg_P1D-m`) | 40–56°S / 66–78°O | `year=/month=/part-0.parquet` | **2024-11…2026-10 completo** (24 meses) |
| ERA5 diaria (`derived-...-daily-statistics`) | 40–56°S / 66–78°O | `year=/month=/part-0.parquet` | **2021-04 completo** (95.550 filas, 30 días) |

Comandos:

```bash
PYTHONPATH=src python scripts/ingest_my.py 4km --start 2021-04-01 --end 2021-04-01
PYTHONPATH=src python scripts/ingest_my.py 300m --months 2016-04 2021-04 2026-10
PYTHONPATH=src python scripts/ingest_nrt.py --start 2026-12-13 --end 2026-12-13
PYTHONPATH=src .venv/bin/python scripts/ingest_chl_api.py --start 2016-01-01 --end 2026-12-06
PYTHONPATH=src .venv/bin/python scripts/ingest_fisica.py glorys --months 2021-04
PYTHONPATH=src .venv/bin/python scripts/ingest_fisica.py phy --months 2026-10
PYTHONPATH=src .venv/bin/python scripts/ingest_era5.py --months 2021-04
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

## E2.3 — GLORYS12V1 y PHY (superficie completa)

- **GLORYS12V1** `cmems_mod_glo_phy_my_0.083deg_P1D-m` versión `202311`:
  **130 meses** (2016-01 → 2026-10), variables `thetao`, `so`, `uo`, `vo`,
  `mlotst` a ~0,49 m; `depth` excluido.
- **PHY operacional** `cmems_mod_glo_phy_*_anfc_0.083deg_P1D-m` versión
  `202406`: **24 meses** (2024-11 → 2026-10), con 4 descargas separadas
  (`thetao`, `so`, `cur`, `mlotst`).
- Ambos usan recorte 40–56°S / 66–78°O y Parquet mensual. La extracción por
  sitio (`scripts/build_physical.py`) usa el píxel oceánico válido más cercano
  dentro de 0,5°: 83.097 sitio-días GLORYS, 90,5 % con dato; 19/21 sitios
  (120008 y 120054 sin píxel dentro del radio).
- **Pendiente:** la ingesta es solo 0,5 m; falta descargar 20 m para la
  estratificación ΔT 0–20 m de E3.2.

## E2.4 — ERA5 diaria (piloto 2021-04 completo)

`scripts/ingest_era5.py` usa `derived-era5-single-levels-daily-statistics`:
`daily_mean` para `u10`/`v10`/`t2m` y `daily_sum` para `ssrd`/`tp`, con recorte
40–56°S / 66–78°O. Las dos peticiones de 2021-04 terminaron en CDS; CDS devolvió
un ZIP con un NetCDF por variable (el script ya lo soporta) y se escribió
`data/processed/era5/year=2021/month=04/part-0.parquet`: **95.550 filas**,
30 días, sin nulos en las cinco variables. El piloto queda completo; falta el
backfill de los demás meses y su unión al índice.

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
- **GLORYS12V1/PHY:** superficie completa (130 y 24 meses). Falta 20 m para estratificación; el píxel más cercano deja sin física a 2 controles de Magallanes.
- **ERA5:** piloto 2021-04 completo (95.550 filas); falta backfill del resto de meses. La cola de CDS puede tardar horas; no bloquea CHL/física.
- **Climatología (E2.6) y assets Dagster reales** pendientes.
- `data/` no se versiona. Las particiones se regeneran con los comandos de arriba.

## Siguiente

1. Backfill ERA5 de los meses restantes; re-descargar 4 km posterior al 2026-06-18 cuando CMEMS cierre la actualización.
2. Completar backfill GLORYS12V1/PHY y NRT 300 m.
3. E2.6 (climatología), assets Dagster reales y tests de calidad de física/ERA5.
