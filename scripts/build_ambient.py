#!/usr/bin/env python
"""Une CHL, física y placeholders ERA5 en la tabla semanal por sitio (E3.2).

La tabla resultante es **parcial**: las columnas de ERA5 y estratificación
quedan vacías hasta que terminen la cola de CDS y el backfill de 20 m. No se
imputan: los valores ausentes quedan en ``NaN`` y se documentan.

Uso::

    PYTHONPATH=src .venv/bin/python scripts/build_ambient.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from fan_risk.features.site_series import site_metadata


def _weekly_physical(daily: pd.DataFrame) -> pd.DataFrame:
    data = daily.copy()
    data["date"] = pd.to_datetime(data["date"])
    data["week_start"] = (
        data["date"] - pd.to_timedelta(data["date"].dt.day_of_week, unit="D")
    ).dt.normalize()
    grouped = data.groupby(["site_key", "week_start"], sort=True)
    out = grouped.agg(
        sst=("sst", "median"),
        sal=("sal", "median"),
        mld=("mld", "median"),
        uo=("uo", "median"),
        vo=("vo", "median"),
        current_speed=("current_speed", "median"),
        physics_distance_deg=("physics_distance_deg", "mean"),
        physics_available=("available", "mean"),
        physics_n_days=("date", "nunique"),
    ).reset_index()
    return out


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weekly-chl", default="data/processed/fact_anomaly_site_week.parquet")
    parser.add_argument("--monthly-chl", default="data/processed/fact_anomaly_site_month.parquet")
    parser.add_argument("--physical", default="data/processed/fact_physical_site_day.parquet")
    parser.add_argument("--sites", default="reports/spike/C4_sites.csv")
    parser.add_argument("--out-dir", default="data/processed")
    args = parser.parse_args(argv[1:])

    weekly = pd.read_parquet(args.weekly_chl)
    monthly = pd.read_parquet(args.monthly_chl)
    daily = pd.read_parquet(args.physical)
    sites = site_metadata(pd.read_csv(args.sites))

    w4 = weekly.rename(
        columns={
            "z_median": "z_chl",
            "chl_median": "chl_4km",
            "coverage_frac": "coverage_frac",
        }
    )[
        [
            "site_key",
            "week_start",
            "z_chl",
            "chl_4km",
            "coverage_frac",
            "z_p90",
            "frac_z_gt2",
            "n_days",
            "n_valid_days",
        ]
    ].copy()
    w4["week_start"] = pd.to_datetime(w4["week_start"])
    w4["month_start"] = w4["week_start"].dt.to_period("M").dt.to_timestamp()

    m3 = monthly.rename(
        columns={
            "z": "z_chl_300m",
            "chl_median": "chl_300m",
            "coverage_frac": "coverage_300m",
            "anom_ratio": "anom_ratio_300m",
        }
    )[
        [
            "site_key",
            "month_start",
            "z_chl_300m",
            "chl_300m",
            "coverage_300m",
            "anom_ratio_300m",
        ]
    ].copy()
    m3["month_start"] = pd.to_datetime(m3["month_start"])
    w4 = w4.merge(m3, on=["site_key", "month_start"], how="left", validate="m:1")

    phys = _weekly_physical(daily)
    phys = phys.rename(columns={})
    merged = w4.merge(phys, on=["site_key", "week_start"], how="left", validate="m:1")
    meta = sites[["site_key", "evento", "rol", "acs"]]
    merged = merged.merge(meta, on="site_key", how="left", validate="m:1")

    # Contrato de columnas para el índice v0. Aún no hay ERA5 ni 20 m;
    # se dejan NaN para no inventar ni imputar valores.
    for col in ("wind", "ssrd", "tp7d", "wind_z", "ssrd_z", "tp7d_z", "stratification_z"):
        merged[col] = np.nan
    # Fecha de cierre de la semana; el backtest as-of de S4 reemplazará esta
    # disponibilidad por la latencia real de cada producto.
    merged["available_at"] = merged["week_start"] + pd.Timedelta(days=7)

    merged = merged.sort_values(["site_key", "week_start"], kind="stable").reset_index(drop=True)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    destino = out_dir / "fact_ambient_site_week.parquet"
    merged.to_parquet(destino, index=False)
    print(f"tabla semanal parcial: {len(merged)} filas -> {destino}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
