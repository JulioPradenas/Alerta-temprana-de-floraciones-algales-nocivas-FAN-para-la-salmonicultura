# S3 — Índice v0, física 0–20 m y ERA5 (E3.3/E3.2)

**Fecha:** 16-dic-2026 · **Estado:** E3.2 completo (CHL, física 0–20 m y ERA5) y E3.3 corrida final con los cuatro precursores. Es una corrida de integración, **no** una validación de eventos; el backtest as-of es E4.

## E3.3 — índice de riesgo v0

Configuración versionada: `config/index_v0.yaml`. Reglas:

- `alerta`: `z_chl ≥ 2` durante **2 semanas consecutivas** y cobertura ≥ 0,15.
- `vigilancia`: `z_chl ≥ 1` **o** al menos **2 precursores fuertes**.
- `normal`: sin señal ni precursores.
- `sin_dato`: cobertura insuficiente, `z_chl` ausente o línea base incompleta. No se convierte en `normal` por defecto.

Precursores (peso 0,25 cada uno):

| Variable | Dirección | Umbral |
|---|---|---:|
| `wind_z` (viento) | baja | ≤ -1 |
| `ssrd_z` (radiación) | alta | ≥ 1 |
| `tp7d_z` (lluvia 7 d) | baja | ≤ -1 |
| `stratification_z` (Δdensidad 0–20 m) | alta | ≥ 1 |

`src/fan_risk/index.py` calcula persistencia por sitio (semanas exactamente a 7 días), el nivel, el score de precursores y una explicación JSON por fila con valor, umbral, peso, contribución y disponibilidad de cada variable. Si falta un precursor, queda `disponible=false`; no se asume riesgo bajo. Pruebas: `tests/test_index.py` (niveles, persistencia, cobertura, precursores, explicación).

**Corrida final:** `fact_ambient_site_week.parquet` tiene **11.991 filas** (21 sitios × 571 semanas, 2015-12-28→2026-11-30). La física 0–20 m está disponible en 10.754 semanas (566 × 19 sitios; faltan los controles 120008 y 120054) y ERA5 en 11.886 semanas (566 × 21 sitios). Sobre esa tabla, `risk_site_week.parquet` quedó en **8.332 `normal`, 1.669 `vigilancia`, 213 `alerta` y 1.777 `sin_dato`**.

La corrida preliminar sin ERA5 ni estratificación (8.482 `normal`, 1.519 `vigilancia`, 213 `alerta`, 1.777 `sin_dato`) deja ver el efecto de completar los precursores: 150 site-semanas pasaron de `normal` a `vigilancia`, sin cambiar alertas ni `sin_dato`. Las alertas dependen solo de `z_chl` persistente y cobertura, de ahí que sigan en 213 (no aumentaron porque el índice no cambió sus reglas). Hay 439 site-semanas con ≥2 precursores fuertes y 69 con ≥3; por variable: `wind_z` 388, `ssrd_z` 318, `tp7d_z` 880 y `stratification_z` 1.375.

**Lectura honesta de las 213 alertas:** 212 pertenecen a sitios del grupo Magallanes 2026 y 1 a un sitio del grupo Comau 2021 (103312, mayo-2016); por año caen mayoritariamente fuera de 2026 (178 en 2016–2025 y 35 en 2026). Esa carga histórica indica que los umbrales/la climatología de CHL 4 km deben revisarse en S4; no se presenta como validación ni como “riesgo” de los sitios.

## E3.2 — física 0–20 m y ERA5

Scripts: `scripts/build_physical.py`, `scripts/build_ambient.py`, `scripts/build_atmosfera.py`; módulos `src/fan_risk/features/physical.py` y `era5.py`.

- GLORYS/PHY tienen ~0,083° (~9 km); muchos centros C4 están en fiordos y el píxel del centro es tierra. Se usa el **píxel oceánico válido más cercano dentro de 0,5°** (en superficie y a 20 m) y se guarda `physics_distance_deg` / `physics_distance_20m_deg`; no se imputa.
- GLORYS/PHY se ingestaron con superficie (0,5 m) y nivel a ~21,6 m (21,5–21,7 m; 21,59882 m verificado). `fact_physical_site_day` final: **83.097 filas** (21 sitios × 3.957 días, 2016-01-01→2026-10-31), **75.183 con física y estratificación (90,5 %)**, 19/21 sitios con píxel dentro de 0,5°. Los controles de Magallanes 120008 y 120054 quedan sin física (~0,78° del píxel más cercano). La tabla final usa `source=glorys`.
- Variables: `sst`, `sal`, `mld`, `uo`, `vo`, `current_speed`, `thetao_20m`, `so_20m`, `stratification_dt = sst - thetao_20m` y `stratification_drho = rho(20 m) - rho(superficie)` con EOS-80. `stratification_available` marca ambas capas finitas; no hay imputación.
- ERA5: backfill 2016-01→2026-10 con **130 particiones**. El piloto oficial CDS 2021-04 (95.550 filas, 30 días) se conservó; los otros 129 meses se descargaron del espejo ERA5 de Open-Meteo (`models=era5`) tras quedar la cola del CDS en horas por petición (ver `reports/s2_ingesta.md`). Validación contra el piloto en los 21 sitios: viento corr 0,999997 (dif. máx. 0,020 m/s), radiación y lluvia casi idénticas; **T2m difiere hasta ~3,6 K** por ajuste de elevación y se usa solo como contexto. No se calculan **rachas**: ERA5 aquí es media diaria.
- `fact_atmosfera_site_day`: **83.097 filas** (21 × 3.957 días, 100 % `available`, distancia máxima 0,131°). `fact_atmosfera_site_week`: **11.886 filas**. La lluvia acumulada 7 d no puentea huecos y las anomalías usan mediana/MAD por día del año (ventana ±15 d, leave-one-year-out, mínimo 30 observaciones, sin log).

## Límites y qué falta

1. **Latencia:** `available_at` es provisional (`week_start + 7 d`). El backtest as-of de S4 debe modelar la latencia real (MY diario ≈ 8 días, 300 m ≈ 2 meses, ERA5T ≈ 5 días, NRT ≈ 1 día).
2. **ERA5 oficial:** reemplazar los 129 meses Open-Meteo por CDS cuando la cola lo permita (`scripts/ingest_era5.py --force`); los Parquet llevan `version` para auditar el origen. Los meses de Open-Meteo guardan solo 12 celdas 0,25° (las de los 21 centros).
3. **Resolución:** la física a 0,083° no resuelve varios fiordos; incluso con el píxel más cercano, la representatividad local es limitada. Queda explícito en el dashboard e informe.
4. **Cobertura:** 2 controles de Magallanes sin física; 1.777 site-semanas `sin_dato` por cobertura de CHL < 0,15; `tp7d` no existe las primeras/últimas semanas incompletas.
5. **Validación:** esta corrida no es validación. En S4 revisar la carga de alertas históricas y los umbrales; E2.6 (climatología oficial), NRT 300 m, Dagster real y latencias as-of siguen abiertos.

`ERA5` y la física ya no bloquean el índice; el siguiente paso es E4 (backtest as-of) y la revisión de umbrales.
