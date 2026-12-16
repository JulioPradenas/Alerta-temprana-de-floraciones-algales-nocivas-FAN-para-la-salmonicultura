#!/usr/bin/env python
"""Une CHL, física (0–20 m) y ERA5 en la tabla semanal por sitio (E3.2).

Requiere ``fact_ambient_site_week`` ya integrado con la física de 20 m
(``thetao_20m``, ``so_20m``, ``stratification_dt``, ``stratification_drho``)
y la tabla de anomalías ERA5 semanales (``wind_z``, ``ssrd_z``, ``tp7d_z``)
generada por ``scripts/build_atmosfera.py``. No imputa valores.

Uso::

    PYTHONPATH=src .venv/bin/python scripts/build_ambient.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from fan_risk.features.physical import add_stratification_z
from fan_risk.features.site_series import site_metadata


def _weekly_physical(daily: pd.DataFrame) -> pd.DataFrame:
    data = daily.copy()
    data["date"] = pd.to_datetime(data["date"])
    data["week_start"] = (
        data["date"] - pd.to_timedelta(data["date"].dt.day_of_week, unit="D")
    ).dt.normalize()
    grouped = data.groupby(["site_key", "week_start"], sort=True)
    spec: dict[str, tuple[str, object]] = {
        "sst": ("sst", "median"),
        "sal": ("sal", "median"),
        "mld": ("mld", "median"),
        "uo": ("uo", "median"),
        "vo": ("vo", "median"),
        "current_speed": ("current_speed", "median"),
        "physics_distance_deg": ("physics_distance_deg", "mean"),
        "physics_available": ("available", "mean"),
        "physics_n_days": ("date", "nunique"),
    }
    for col, agg in (
        ("thetao_20m", "median"),
        ("so_20m", "median"),
        ("stratification_dt", "median"),
        ("stratification_drho", "median"),
        ("stratification_available", "mean"),
        ("physics_distance_20m_deg", "mean"),
    ):
        if col in data.columns:
            spec[col] = (col, agg)
    return grouped.agg(**spec).reset_index()


def _weekly_stratification_z(daily: pd.DataFrame) -> pd.DataFrame:
    """Añade ``stratification_z`` diaria y la agrega por semana (mediana)."""
    if "stratification_drho" not in daily.columns:
        return pd.DataFrame(columns=["site_key", "week_start", "stratification_z"])
    data = add_stratification_z(daily)
    data["date"] = pd.to_datetime(data["date"])
    data["week_start"] = (
        data["date"] - pd.to_timedelta(data["date"].dt.day_of_week, unit="D")
    ).dt.normalize()
    return (
        data.groupby(["site_key", "week_start"], sort=True)["stratification_z"]
        .median()
        .reset_index()
    )


def _weekly_atmosfera(weekly_era5: pd.DataFrame) -> pd.DataFrame:
    """Columnas atmosféricas semanales listas para el índice."""
    rename = {
        "wind": "wind",
        "ssrd": "ssrd",
        "tp7d": "tp7d",
        "wind_z": "wind_z",
        "ssrd_z": "ssrd_z",
        "tp7d_z": "tp7d_z",
        "era5_distance_deg": "era5_distance_deg",
        "era5_available": "era5_available",
        "era5_n_days": "era5_n_days",
    }
    present = {k: v for k, v in rename.items() if k in weekly_era5.columns}
    return weekly_era5[["site_key", "week_start", *present.keys()]].rename(columns=present)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weekly-chl", default="data/processed/fact_anomaly_site_week.parquet")
    parser.add_argument("--monthly-chl", default="data/processed/fact_anomaly_site_month.parquet")
    parser.add_argument("--physical", default="data/processed/fact_physical_site_day.parquet")
    parser.add_argument("--era5-weekly", default="data/processed/fact_atmosfera_site_week.parquet")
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
    merged = w4.merge(phys, on=["site_key", "week_start"], how="left", validate="m:1")

    strat_z = _weekly_stratification_z(daily)
    if len(strat_z):
        merged = merged.merge(strat_z, on=["site_key", "week_start"], how="left", validate="m:1")
    if "stratification_z" not in merged.columns:
        merged["stratification_z"] = np.nan
    merged["stratification_z"] = pd.to_numeric(merged["stratification_z"], errors="coerce")

    if Path(args.era5_weekly).exists():
        era5_weekly = pd.read_parquet(args.era5_weekly)
        era5 = _weekly_atmosfera(era5_weekly)
        merged = merged.merge(era5, on=["site_key", "week_start"], how="left", validate="m:1")
    else:
        for col in (
            "wind",
            "ssrd",
            "tp7d",
            "wind_z",
            "ssrd_z",
            "tp7d_z",
            "era5_distance_deg",
            "era5_available",
            "era5_n_days",
        ):
            merged[col] = np.nan

    meta = sites[["site_key", "evento", "rol", "acs"]]
    merged = merged.merge(meta, on="site_key", how="left", validate="m:1")

    # Fecha de cierre de la semana; el backtest as-of de S4 reemplazará esta
    # disponibilidad por la latencia real de cada producto (ADR-04).
    merged["available_at"] = merged["week_start"] + pd.Timedelta(days=7)

    merged = merged.sort_values(["site_key", "week_start"], kind="stable").reset_index(drop=True)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    destino = out_dir / "fact_ambient_site_week.parquet"
    merged.to_parquet(destino, index=False)
    print(f"tabla semanal: {len(merged)} filas -> {destino}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
