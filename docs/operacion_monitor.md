# Operación semanal del monitor FAN (S6)

**Versión:** 1.0 · **Fecha:** 16-dic-2026

## Objetivo

Regenerar de forma reproducible el dashboard, el boletín y el último corte del monitor
con un único comando, y comprobar que los artefactos quedan sincronizados con el
protocolo vigente. El monitor es un **nowcast semanal**, no una alerta temprana.

## Comando único

```bash
cd "/Users/julio/Documents/Proyecto algas-DeepseekHS"
PYTHONPATH=src .venv/bin/python scripts/update_monitor_weekly.py
```

El script ejecuta `scripts/build_monitor_dashboard.py`, valida el hash del protocolo,
el disclaimer y las secciones de metodología/ACS, y escribe un manifiesto.

## Qué se actualiza

- `reports/dashboard/index.html` — dashboard estático.
- `reports/monitor_semanal.md` — boletín semanal.
- `data/processed/monitor_latest_site.parquet` — último corte por sitio (no versionado).
- `reports/monitor_weekly_manifest.json` — emisión, versión y SHA-256 del protocolo,
  checks y hashes de los artefactos.

## Prerrequisitos de datos

El comando **no descarga datos**. Antes de ejecutarlo, la ingesta y el cálculo as-of
deben haber actualizado, como mínimo:

- `data/processed/backtest_asof_site_week.parquet`
- `data/processed/fact_site_day_4km.parquet`
- `data/processed/fact_site_day_nrt_4km.parquet` (corte operativo NRT; si falta, se usa MY)
- `data/processed/fact_atmosfera_site_day.parquet`
- `data/processed/fact_physical_site_day.parquet`
- `reports/backtest_asof_eventos.csv`
- `config/asof_v0.yaml`
- `reports/spike/C4_sites.csv` y `reports/eventos/event_catalog.yaml`

Si esos archivos no se actualizaron, el monitor refleja el corte anterior. No debe
presentarse como una lectura del día ni como alerta operacional.

### Actualización del corte NRT (capa operativa)

El corte vivo usa CHL 4 km NRT con latencia modelada de 2 días (1,96 medida). En un
entorno con `.[sci,io]` (zarr<3, s3fs):

```bash
python scripts/ingest_nrt.py --start 2026-11-16 --end 2026-12-13
PYTHONPATH=src .venv/bin/python scripts/build_site_day_4km.py \
  --partitions-dir data/processed/chl_nrt_4km \
  --start 2026-11-16 --end 2026-12-13 \
  --out data/processed/fact_site_day_nrt_4km.parquet
PYTHONPATH=src .venv/bin/python scripts/update_monitor_weekly.py
```

`update_monitor_weekly.py` detecta el snapshot NRT, lo regenera con
`build_nrt_live_monitor.py` y luego reconstruye dashboard/boletín. Si no existe
`fact_site_day_nrt_4km.parquet`, el dashboard cae a MY y lo indica en el encabezado.
La ingesta NRT **no** está incluida en el ejecutable semanal; sigue siendo un paso de
datos separado.


## Automatización semanal en GitHub Actions (principal)

La ejecución programada está en `.github/workflows/monitor-weekly.yml`:

- Corre los **lunes 12:30 UTC** (09:30 Chile continental en invierno) y también
  se puede lanzar con `workflow_dispatch`.
- Descarga el snapshot operativo estático desde el release de datos
  [`monitor-data-v1`](https://github.com/JulioPradenas/fan-salmonicultura-chile/releases/tag/monitor-data-v1)
  (`fan-monitor-data-v1.tar.gz`): historia CHL 4 km MY, as-of del backtest y
  contexto ERA5/física.
- Ejecuta `scripts/refresh_nrt_monitor.py --window-days 28`: consulta STAC,
  descarga los días NRT nuevos, falla si el último día tiene más de 7 días de
  edad, reconstruye la serie sitio-día NRT y regenera el monitor.
- Corre los tests sin red y publica el dashboard, boletín, reportes y docs en
  **GitHub Pages** (el workflow usa `configure-pages`/`deploy-pages`).
- El snapshot de datos es estático; si cambia la historia MY o el as-of hay que
  reemplazar el asset. El NRT operativo se refresca en cada corrida. El sitio publicado queda en
<https://juliopradenas.github.io/fan-salmonicultura-chile/>.

El workflow también descarga el log prospectivo del release `monitor-data-v1`,
registra la emisión con `scripts/record_prospective_log.py` (solo desde
2026-12-21), regenera el reporte con `scripts/render_prospective_report.py` y
actualiza el asset `prospective-log-2026-27.csv`. El protocolo está en
`docs/protocolo_prospectivo.md`; el reporte público, en
`https://juliopradenas.github.io/fan-salmonicultura-chile/reports/prospective/estado.md`.

## Programación local (opcional)

GitHub Actions es el scheduler principal. Si además se quiere ejecutar cada lunes en
la máquina local, un ejemplo de entrada de cron es:

```cron
0 9 * * 1 cd "/Users/julio/Documents/Proyecto algas-DeepseekHS" && PYTHONPATH=src .venv/bin/python scripts/update_monitor_weekly.py >> data/processed/monitor_weekly.log 2>&1
```

Esa línea (o un `launchd` equivalente) debe crearse explícitamente en el sistema
operativo. El workflow de Actions ya publica en Pages; el cron local es una
alternativa para pruebas o para operar sin depender de GitHub Actions.

## Verificación

```bash
PYTHONPATH=src /tmp/fantest/bin/python -m pytest -q -m 'not network'
```

Los tests comprueban que el boletín, el dashboard y el manifiesto contienen el mismo
SHA-256 del protocolo y las secciones obligatorias. Si se edita el protocolo, hay que
regenerar con el comando único antes de commitear.
