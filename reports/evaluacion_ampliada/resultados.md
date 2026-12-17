# Evaluación histórica ampliada — resultados

**Protocolo pre-registrado:** `docs/protocolo_evaluacion_ampliada.md` (v1.0, SHA-256 `ad0bafec33d72c81cc37ea0d5eaa318d83bc2b61e7feb0c9bd1fb064d6944a9c`).
**Ejecutado:** 2026-12-16 23:04 America/Santiago (2026-12-17 02:04:21 UTC) · **Script:** `scripts/evaluacion_ampliada.py` · **Features:** 89.232 filas de 156 sitios × 572 emisiones semanales (2016-01-04 → 2026-12-14).
**Estado:** resultado calculado **después** de congelar el protocolo y el hash. No se modificaron umbrales, persistencia, fechas ni sitios después de ver este resultado.

## Resultado principal

**0 de 6 eventos nuevos evaluables tuvieron alerta en la ventana primaria de 7–14 días.** No se cumple el criterio pre-registrado de replicación (≥ 2/6). Sobre los nueve eventos de mortalidad el recuento es **0/9** (los tres originales tampoco tienen alerta en la ventana, consistente con S4). Con n = 6 esta es una prueba descriptiva de replicación histórica, no una validación prospectiva.

No se ajusta el índice ni se cambia el producto: el no-go de alerta temprana de S4 sigue vigente y el producto vigente sigue siendo el monitor semanal/nowcast.

## Cohorte primaria — seis eventos nuevos

Ventana: emisiones `week_start` entre `fecha - 14 d` y `fecha - 7 d`. Un evento es evaluable si al menos un sitio de caso tiene `z_chl` válido en la ventana. `n casos` = centros de caso del C4 usado; `sitios-semana evaluables` = filas caso×emisión evaluables. La fecha es la de referencia pre-registrada: las marcadas `date_exact=false` usan la fecha de reporte, no la de inicio biológico.

| Evento | Fecha ref. | `date_exact` | n casos | Sitios-semana eval. | máx. `z_chl` casos | Alerta en ventana |
|---|---:|---:|---:|---:|---:|---|
| `chiloe_pilpilehue_2019` | 2019-03-14 | true | 14 | 14 | −0,11 | no |
| `quellon_tepun_2020` | 2020-04-02 | true | 23 | 22 | 1,35 | no |
| `aysen_2022` | 2022-01-13 | false | 41 | 37 | 1,63 | no |
| `reloncavi_2023` | 2023-11-29 | false | 3 | 3 | −0,27 | no |
| `hornopiren_2024` | 2024-04-19 | false | 29 | 28 | −0,06 | no |
| `aysen_2024` | 2024-01-09 | false | 8 | 5 | 0,99 | no |

**Totales primarios:** 118 centros de caso en el catálogo, **109 sitios-semana evaluables**, **0 sitios-semana con alerta**. Ningún evento nuevo alcanzó `z_chl ≥ 2` en la ventana (máximo 1,63, Aysén 2022). Dos eventos tuvieron señal CHL moderada `z_chl ≥ 1` (Quellón 2020 y Aysén 2022); no es el nivel `alerta` ni equivale a anticipar el evento.

## Cohortes secundaria y descriptiva

| Evento | Fecha ref. | `date_exact` | Evaluable | Máx. `z_chl` casos | Alerta en ventana | Alerta en 30 d previos |
|---|---:|---:|---|---:|---|---|
| `reloncavi_2016` | 2016-03-01 | false | sí | 0,40 | no | no |
| `comau_2021` | 2021-04-02 | true | sí | 0,87 | no | no |
| `magallanes_2026` | 2026-10-09 | true | sí | 3,20 | no | **sí, 4 días antes** |
| `reloncavi_2019_prealerta` | 2019-10-24 | false | sí | −0,48 | no | no |

- Los tres eventos originales reproducen S4: **0/3 alertas en la ventana 7–14 d**; Magallanes pasa a `alerta` **4 días antes**, fuera de la ventana, con `alerta_previa_30d=true`.
- `reloncavi_2019_prealerta` es una declaración sin mortalidad: solo descriptiva, fuera de los denominadores primarios.

## Señales CHL por regla

| Regla | Primaria (6) | Secundaria (3) | Total (9) |
|---|---:|---:|---:|
| Índice v0, **`alerta`** (z ≥ 2 × 2 semanas) | **0/6** | 0/3 | 0/9 |
| `z_chl ≥ 2` sin persistencia | 0/6 | 1/3 | 1/9 |
| Señal CHL moderada `z_chl ≥ 1` | 2/6 | 1/3 | 3/9 |

El único evento secundario con `z_chl ≥ 2` sin persistencia es Magallanes; el v0 exige dos semanas y solo llegó a `alerta` 4 días antes. Las tres filas están en `reports/evaluacion_ampliada/reglas.csv`.

## Carga de alertas fuera de eventos

Periodo 2017-01-02 → 2025-12-29, misma definición que S4 pero excluyendo ±14 días alrededor de cualquiera de los 9 eventos de mortalidad para los sitios de su evento asignado (pre-registrado). Los sitios de ACS 2 (reutilizados por `reloncavi_2023`) se excluyen también en la ventana de 2023.

| Ámbito | Sitios | Sitios-semana evaluables | Alertas | Tasa |
|---|---:|---:|---:|---:|
| C4 original (21) | 21 | 8.372 | 91 | **1,09 %** |
| C4 ampliado (156) | 156 | 66.622 | 210 | **0,32 %** |
| Sitios nuevos (135) | 135 | 58.250 | 119 | **0,20 %** |
| ACS-semana (24 ACS) | 24 ACS | 11.196 ACS-semana | 53 ACS-semana | **0,47 %** |

La tasa original con la definición ampliada es 91/8.372 = 1,09 %; en S4 con la exclusión original era 91/8.388 = 1,08 %. El numerador no cambia: la diferencia de 16 sitio-semanas es por excluir la ventana de `reloncavi_2023` en los cinco sitios de ACS 2 que comparte con 2016. La señal CHL moderada (`z_chl ≥ 1`) tiene tasa 10,34 % en el C4 original, 10,43 % en los 156 sitios y 10,44 % en los 135 nuevos. Detalle en `reports/evaluacion_ampliada/carga.csv` y `carga_acs.csv`.

## Sensibilidad pre-registrada

Rejilla completa publicada en `sensibilidad.csv` (6 eventos primarios; carga sobre los 156 sitios). Cada celda es **eventos con alerta / 6 (tasa de alerta fuera de eventos)**:

| z \ persistencia | 1 | 2 | 3 |
|---|---|---|---:|
| 1,5 | 1/6 (4,55 %) | 0/6 (0,74 %) | 0/6 (0,07 %) |
| 2,0 | 0/6 (2,22 %) | **0/6 (0,32 %)** | 0/6 (0,03 %) |
| 2,5 | 0/6 (1,35 %) | 0/6 (0,16 %) | 0/6 (0,02 %) |
| 3,0 | 0/6 (0,78 %) | 0/6 (0,11 %) | 0/6 (0,01 %) |

La combinación `z ≥ 1,5` con persistencia 1 alertó a un evento de seis, con carga de 4,55 %; todas las demás combinaciones alertaron a 0/6. Es una tabla de sensibilidad, **no** una regla adoptada: bajar el umbral o la persistencia sería un cambio post hoc y no se hace.

## Lectura y límites

- **Resultado negativo de replicación:** con la regla v0 y los datos as-of, no aparece la alerta primaria en los seis eventos nuevos. No se reinterpreta como ausencia de riesgo ni como prueba de que la señal no exista en otros eventos.
- **Solo dos eventos nuevos tienen fecha de inicio explícita** (Chiloé 2019 y Quellón 2020). En los otros cuatro la fecha de referencia es la de reporte, posterior o simultánea al evento probable; por eso los “lead times” no son medibles aquí y un resultado positivo tampoco habría demostrado alerta temprana. El resultado negativo debe leerse como “sin alerta en la ventana respecto de la fecha de referencia pre-registrada”.
- **Solo se evaluó la regla CHL primaria.** No se ampliaron ERA5/GLORYS a los sitios nuevos: los precursores, el nivel `vigilancia` completo y las comparaciones con índice completo quedan fuera de alcance. El baseline CHL sí está reportado.
- **Sitios:** casos = todos los centros con coordenada de la ACS afectada (no mortalidad individual verificada); controles de conveniencia en ACS vecinas. El C4 ampliado no es una muestra aleatoria.
- **Sin prueba de significación** con n = 6 (o 9 incluyendo los originales): se informan numeradores y denominadores. Los tres eventos originales son evidencia previa, no nueva.
- **Datos:** features CHL 4 km MY as-of con latencia 8 d, climatología con años previos y ventana móvil de 7 días, construidas con el mismo código que S4. Se comprobó que en los 21 sitios originales `z_chl`, `coverage_frac` y la bandera `alerta` coinciden exactamente con `backtest_asof_site_week.parquet` (12.012 filas; 213 alertas en ambos).

## Reproducción

Desde la raíz del repositorio:

```bash
# 1) catálogo de 156 sitios (21 originales + 135 del C4 ampliado)
PYTHONPATH=src .venv/bin/python scripts/build_asof_ampliado.py --sites-only

# 2) serie diaria CHL 4 km en los 156 sitios (dos periodos)
PYTHONPATH=src .venv/bin/python scripts/build_site_day_4km.py \
  --sites data/processed/c4_sites_ampliado_union.csv \
  --partitions-dir data/processed/chl_4km \
  --out data/processed/fact_site_day_4km_ampliado.parquet
PYTHONPATH=src .venv/bin/python scripts/build_site_day_4km.py \
  --sites data/processed/c4_sites_ampliado_union.csv \
  --partitions-dir data/processed/chl_4km_hist \
  --start 2011-01-01 --end 2015-12-31 \
  --out data/processed/fact_site_day_4km_ampliado_2011_2015.parquet

# 3) features as-of (latencia 8 d, ventana 7 d, años previos)
PYTHONPATH=src .venv/bin/python scripts/build_asof_ampliado.py

# 4) evaluación y tablas
PYTHONPATH=src .venv/bin/python scripts/evaluacion_ampliada.py
```

Hashes de entrada y salida en `reports/evaluacion_ampliada/manifiesto.json` (`protocolo_sha256`, `config_sha256`, `features_sha256`). Las tablas de resultados son `eventos.csv`, `reglas.csv`, `carga.csv`, `carga_acs.csv` y `sensibilidad.csv`; `sitios_evento.csv` contiene el emparejamiento evento→sitio.
