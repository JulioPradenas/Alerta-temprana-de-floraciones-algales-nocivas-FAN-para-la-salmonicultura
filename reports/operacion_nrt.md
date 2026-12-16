# Capa operativa NRT del monitor semanal (16-dic-2026)

**Cambio:** el corte vivo del monitor usa **CHL 4 km NRT** cuando hay datos recientes.
El backtest histórico y las series de casos siguen usando **CHL 4 km MY**.
Motivo: C3 midió **1,96 días** de latencia NRT contra **8,96 días** de MY; el NRT permite
un corte 6 días más fresco, pero no puede validar 2016 ni 2021 (empieza en 2023-10).

## Implementación

1. Se ingirieron **28 días de NRT 4 km** (2026-11-16 → 2026-12-13) con el mismo recorte
   regional y esquema que MY (`scripts/ingest_nrt.py`).
2. Se construyó la serie diaria por sitio NRT
   (`data/processed/fact_site_day_nrt_4km.parquet`, 21 sitios × 28 días).
3. `scripts/build_nrt_live_monitor.py` calcula la anomalía as-of con NRT para las
   últimas 3 emisiones y conserva la climatología histórica MY (solo años anteriores).
   El corte operativo se emite con **latencia 2 días** (valor observado 1,96); para la
   emisión 2026-12-14 el cutoff es **2026-12-12**.
4. `scripts/build_monitor_dashboard.py` detecta el snapshot NRT y lo usa para el estado
   del último corte; si no existe, usa el as-of MY como fallback. El contexto ERA5/física
   sigue viniendo del as-of MY.
5. `scripts/update_monitor_weekly.py` regenera el snapshot NRT (si existe
   `fact_site_day_nrt_4km.parquet`) y luego dashboard/boletín/manifiesto.

## Resultado del corte 2026-12-14 (NRT cutoff 2026-12-12)

| Estado | Centros |
|---|---:|
| Anomalía fuerte (`z ≥ 2`, 1 semana) | 7 |
| Sin anomalía | 11 |
| Sin dato | 3 |
| Anomalía moderada | 0 |
| Anomalía fuerte sostenida | 0 |

Los 7 centros con anomalía fuerte son casos de Magallanes 2026 (z NRT 2,66–3,48;
cobertura 33–67 %; 6–7 días válidos de 7). La semana NRT anterior (cutoff 2026-12-05)
tuvo z 1,52–1,84 en esos mismos sitios, por lo que la persistencia es 1 semana y el
estado es `anomalia_fuerte`, no `anomalia_fuerte_sostenida`.

El corte MY anterior (cutoff 2026-12-06) mostraba 7 anomalías moderadas (z 1,23–1,53)
en esos centros. La diferencia es **frescura del dato**, no un cambio de umbral ni de
regla: el NRT incorpora observaciones del 7–12 de diciembre.

## Por qué no cambia la conclusión S4

- La alerta temprana sigue **no validada**: NRT no tiene historia para 2016 ni 2021;
  el backtest as-of sigue en MY.
- Las categorías del monitor son **descriptivas**; `anomalia_fuerte` no es una alerta
  oficial ni un pronóstico. El monitor no identifica riesgo de empresas ni pérdidas.
- Dashboard publicado: <https://juliopradenas.github.io/fan-salmonicultura-chile/>.
- El corte NRT es un nowcast: informa condiciones observadas recientes. La ausencia de
  anomalía no implica ausencia de riesgo.

## Controles y límites

- **Empalme NRT/MY:** en los días solapados (2026-11-16 → 2026-12-06) los valores
  diarios de CHL y cobertura son muy cercanos; no se detectó un salto grande. Aun así,
  NRT y MY son productos distintos y el empalme debe monitorearse. La climatología de
  años anteriores permanece en MY.
- **Cobertura:** los 7 casos de Magallanes tienen 6–7 días válidos en la ventana y
  cobertura de 33–67 %; los huecos no se imputan.
- **No es alerta:** el protocolo 1.1 cambia la fuente del corte operativo, no la regla
  de alerta temprana ni sus umbrales.
- **Ingesta:** la descarga NRT no está en el ejecutable semanal; requiere el extra
  `.[sci,io]` (zarr<3, s3fs) y ejecutar `scripts/ingest_nrt.py`. Un scheduler que
  automatice esa descarga sigue pendiente.

## Reproducción

```bash
# Entorno con extras sci+io (zarr<3, s3fs)
python scripts/ingest_nrt.py --start 2026-11-16 --end 2026-12-13
PYTHONPATH=src .venv/bin/python scripts/build_site_day_4km.py \
  --partitions-dir data/processed/chl_nrt_4km \
  --start 2026-11-16 --end 2026-12-13 \
  --out data/processed/fact_site_day_nrt_4km.parquet
PYTHONPATH=src .venv/bin/python scripts/update_monitor_weekly.py
```

El manifiesto (`reports/monitor_weekly_manifest.json`) registra `chl_source: "CHL 4 km NRT"`,
la versión 1.1 del protocolo y los hashes de los artefactos.

## Siguiente

La ingesta y la regeneración semanal quedan automatizadas en
`.github/workflows/monitor-weekly.yml`; el siguiente paso es el registro
prospectivo 2026–27 con métricas pre-registradas. Ver `docs/operacion_monitor.md`.
