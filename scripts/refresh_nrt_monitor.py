#!/usr/bin/env python
"""Refresca NRT 4 km, chequea frescura y regenera el monitor semanal.

Pensado para ejecutarse semanalmente (GitHub Actions o cron local). Descarga la
ventana NRT más reciente (idempotente), construye la serie sitio-día NRT, valida
que el dato no esté vencido y ejecuta ``update_monitor_weekly.py``.

Requiere los extras ``.[sci,io]`` (xarray, zarr<3, s3fs) y red.
"""

from __future__ import annotations

import argparse
import glob
import os
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from fan_risk.features.site_series import build_site_daily_4km, site_metadata
from fan_risk.ingest.copernicus import (
    DATASET_NRT_DIARIO,
    PRODUCT_ID_NRT,
    fetch_stac,
)
from fan_risk.ingest.ingesta import VERSION_NRT_4KM, ingest_nrt_4km

ROOT = Path(__file__).resolve().parents[1]


def _fecha_stac_nrt() -> date:
    """Último día declarado por STAC para el NRT diario 4 km."""
    doc = fetch_stac(PRODUCT_ID_NRT, f"{DATASET_NRT_DIARIO}_{VERSION_NRT_4KM}")
    end = str((doc.get("properties") or {}).get("end_datetime", ""))[:10]
    if not end:
        raise RuntimeError("STAC NRT no trae end_datetime")
    return date.fromisoformat(end)


def _build_daily(paths: list[str], sites_csv: str, out: str) -> pd.DataFrame:
    sites = site_metadata(pd.read_csv(sites_csv))
    daily = build_site_daily_4km(paths, sites)
    destino = Path(out)
    destino.parent.mkdir(parents=True, exist_ok=True)
    daily.to_parquet(destino, index=False)
    return daily


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--window-days", type=int, default=28)
    parser.add_argument("--nrt-dir", default="data/processed/chl_nrt_4km")
    parser.add_argument("--nrt-daily-out", default="data/processed/fact_site_day_nrt_4km.parquet")
    parser.add_argument("--sites", default="reports/spike/C4_sites.csv")
    parser.add_argument(
        "--max-staleness-days",
        type=int,
        default=7,
        help="Falla si el último día NRT declarado tiene más días que este valor.",
    )
    parser.add_argument("--skip-monitor", action="store_true")
    args = parser.parse_args(argv[1:])

    end = _fecha_stac_nrt()
    start = end - timedelta(days=args.window_days - 1)
    lag = (date.today() - end).days
    print(f"NRT STAC: ventana {start} → {end}; edad del último día: {lag} d", flush=True)
    if lag > args.max_staleness_days:
        raise RuntimeError(
            f"dato NRT vencido: último día {end}, edad {lag} d > umbral {args.max_staleness_days} d"
        )
    written = ingest_nrt_4km(start, end, args.nrt_dir, workers=4)
    print(f"NRT: {len(written)} particiones nuevas", flush=True)

    paths = sorted(glob.glob(f"{args.nrt_dir}/year=*/month=*/day=*/part-0.parquet"))
    fechas_validas = [
        p
        for p in paths
        if start
        <= date(
            int(p.split("year=")[1].split("/")[0]),
            int(p.split("month=")[1].split("/")[0]),
            int(p.split("day=")[1].split("/")[0]),
        )
        <= end
    ]
    if not fechas_validas:
        raise FileNotFoundError("no hay particiones NRT en la ventana pedida")
    daily = _build_daily(fechas_validas, args.sites, args.nrt_daily_out)
    print(
        f"NRT sitio-día: {len(daily)} filas, {daily['date'].nunique()} días -> "
        f"{args.nrt_daily_out}",
        flush=True,
    )
    if args.skip_monitor:
        return 0
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
    )
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "update_monitor_weekly.py")],
        cwd=ROOT,
        env=env,
        check=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
