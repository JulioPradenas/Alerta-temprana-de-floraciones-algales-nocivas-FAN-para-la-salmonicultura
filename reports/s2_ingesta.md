# S2 — Ingesta piloto de CHL (E2.1 y E2.5)

**Fecha:** 14-dic-2026 · **Estado:** pipeline implementado y probado con recortes piloto; **backfill completo pendiente** · **Datos:** `data/processed/` (no versionados)

## Qué se ingirió

| Producto | Recorte | Partición | Muestra |
|---|---|---|---|
| MY 4 km diario (`..._P1D_202611`) | 40–56°S / 66–78°O | `year=/month=/day=/` | **2021-04-01** |
| MY 300 m mensual (`..._P1M_202211`) | buffers ±0,05° de los 21 centros C4 | `year=/month=/centro=/` | **2016-04, 2021-04, 2026-10** (21 sitios × 3 meses) |
| NRT 4 km diario (`..._P1D_202311`) | 40–56°S / 66–78°O | `year=/month=/day=/` | **2026-12-13** |

Comandos:

```bash
PYTHONPATH=src python scripts/ingest_my.py 4km --start 2021-04-01 --end 2021-04-01
PYTHONPATH=src python scripts/ingest_my.py 300m --months 2016-04 2021-04 2026-10
PYTHONPATH=src python scripts/ingest_nrt.py --start 2026-12-13 --end 2026-12-13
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

## Calidad (E2.5)

`fan_risk.ingest.calidad.validar_tabla_chl` y `tests/test_calidad.py` verifican:

- sin nulos en `time`, coordenadas, `flags`, `dataset_id`, `version`, `downloaded_at` (y `centro` en 300 m);
- `flags` en 0..3, `chl` sin infinitos y finito en [0, 1000] mg/m³;
- **cero `chl` finito en píxeles con `flags & LAND`**;
- `coverage_frac`, `land_frac`, `coverage_water_frac`, conteos de flags y máximo de CHL como resumen;
- no se imputa ningún valor: los `NaN` se conservan.

Las 64 particiones generadas pasan el validador y el test de integración.

## Límites explícitos

- **No es el backfill completo.** 4 km: 1 día de ~11 años; 300 m: 3 meses de 127 y solo buffers C4, no el recorte regional completo (40× más denso). El pipeline acepta `--start/--end` y `--months`; falta ejecutarlo en bloque.
- **NRT 4 km tiene solo 1 día de muestra**; NRT 300 m no está ingestado. **GLORYS12V1, PHY y ERA5 no están ingestados** (E2.3–E2.4), y la climatología precomputada tampoco (E2.6).
- El 300 m se guarda en buffers de centros; para features por ACS/recuadro se agrega después desde estas particiones o desde el zarr.
- La cobertura de un buffer no es la del recuadro C2: no reemplaza `coverage_frac` de C2; se reporta por partición.
- `data/` no se versiona. Las particiones se regeneran con los comandos de arriba.

## Siguiente

1. Optimizar 300 m leyendo una caja por evento y recortando los sitios en memoria (hoy lee sitio por sitio).
2. Completar backfill 4 km 2016–2026 y 300 m de los centros C4 en los 127 meses.
3. Completar E2.2 (NRT 300 m); E2.3 (GLORYS/PHY) y E2.4 (ERA5) requieren cuenta/credenciales de CMEMS y CDS; E2.6 (climatología) y los assets Dagster correspondientes.
