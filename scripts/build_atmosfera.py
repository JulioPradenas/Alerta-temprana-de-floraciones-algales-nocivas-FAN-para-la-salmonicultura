#!/usr/bin/env python
"""Construye la serie diaria y semanal por sitio de ERA5 (S3, E3.2).

Lee los Parquet mensuales ya ingestados de ``data/processed/era5``, asigna a
cada centro C4 la celda de rejilla (0,25°) más cercana, calcula viento,
radiación, lluvia acumulada 7 d y sus anomalías robustas por día del año
(leave-one-year-out), y agrega a semana (lunes–domingo). No descarga ni
imputa.

Uso::

    PYTHONPATH=src .venv/bin/python scripts/build_atmosfera.py
"""

from __future__ import annotations

import argparse
import glob
import sys
from pathlib import Path

import pandas as pd

from fan_risk.features.era5 import (
    add_era5_anomalies,
    add_precip_accumulation,
    era5_site_day_from_frame,
    era5_weekly_features,
)
from fan_risk.features.site_series import site_metadata


def _sitios(path: str) -> pd.DataFrame:
    sites = site_metadata(pd.read_csv(path))
    return sites[["site_key", "lat", "lon"]]


def _particiones(base: str) -> list[str]:
    return sorted(glob.glob(f"{base}/year=*/month=*/part-0.parquet"))


def _agregar_semanal(daily: pd.DataFrame) -> pd.DataFrame:
    """Agrega a semana: crudos y anomalías diarias (mediana) por sitio-semana."""
    return era5_weekly_features(daily)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sites", default="reports/spike/C4_sites.csv")
    parser.add_argument("--era5-dir", default="data/processed/era5")
    parser.add_argument("--out-dir", default="data/processed")
    args = parser.parse_args(argv[1:])

    sites = _sitios(args.sites)
    paths = _particiones(args.era5_dir)
    if not paths:
        raise FileNotFoundError(f"no hay particiones ERA5 en {args.era5_dir}")
    partes: list[pd.DataFrame] = []
    for path in paths:
        frame = pd.read_parquet(path)
        partes.append(era5_site_day_from_frame(frame, sites))
    daily = pd.concat(partes, ignore_index=True)
    daily = daily.sort_values(["site_key", "date"], kind="stable").reset_index(drop=True)
    daily = add_precip_accumulation(daily)
    daily = add_era5_anomalies(daily)
    weekly = _agregar_semanal(daily)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    daily_path = out_dir / "fact_atmosfera_site_day.parquet"
    weekly_path = out_dir / "fact_atmosfera_site_week.parquet"
    daily.to_parquet(daily_path, index=False)
    weekly.to_parquet(weekly_path, index=False)
    n_dias = int(daily["date"].nunique())
    print(f"ERA5 diario: {len(daily)} filas, {n_dias} fechas -> {daily_path}", flush=True)
    print(f"ERA5 semanal: {len(weekly)} filas -> {weekly_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
