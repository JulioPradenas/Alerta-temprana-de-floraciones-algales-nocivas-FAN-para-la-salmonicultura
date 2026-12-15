#!/usr/bin/env python
"""Construye series por sitio, climatología y anomalías CHL (S3, E3.1/E2.6).

Lee los Parquet ya ingestados de 300 m (mensual) y 4 km (diario), agrega los
píxeles de cada buffer C4 y calcula la anomalía robusta de ``log10(CHL+0.1)``.
No requiere ERA5 ni descargas: corre sobre ``data/processed``.

Uso::

    PYTHONPATH=src .venv/bin/python scripts/build_signal.py
"""

from __future__ import annotations

import argparse
import glob
import sys
from pathlib import Path

import pandas as pd

from fan_risk.anomaly import log_chlorophyll
from fan_risk.features.climatology import (
    DAY_WINDOW,
    MIN_OBS_DAILY,
    MIN_OBS_MONTHLY,
    add_daily_anomaly,
    add_monthly_anomaly,
    climatology_doy,
    climatology_month,
    monthly_anomalies,
    weekly_anomalies,
)
from fan_risk.features.site_series import (
    site_buffer_mask,
    site_metadata,
    summarize_site_pixels,
)

BUFFER_DEG = 0.05


def _sitios(path: str) -> pd.DataFrame:
    sites = site_metadata(pd.read_csv(path))
    if sites["site_key"].duplicated().any():
        raise ValueError("sitios con site_key duplicado")
    return sites


def _particiones_4km(base: str) -> list[str]:
    paths = glob.glob(f"{base}/year=*/month=*/day=*/part-0.parquet")
    return sorted(paths)


def _particiones_300m(base: str) -> list[str]:
    paths = glob.glob(f"{base}/year=*/month=*/centro=*/part-0.parquet")
    return sorted(paths)


def build_site_daily_4km(paths: list[str], sites: pd.DataFrame) -> pd.DataFrame:
    """Serie diaria por sitio desde las particiones regionales de 4 km."""
    if not paths:
        raise FileNotFoundError("no hay particiones 4 km")
    first = pd.read_parquet(paths[0], columns=["latitude", "longitude"])
    masks = [
        site_buffer_mask(
            first["latitude"].to_numpy(),
            first["longitude"].to_numpy(),
            lat=float(row.lat),
            lon=float(row.lon),
            buffer_deg=BUFFER_DEG,
        )
        for row in sites.itertuples(index=False)
    ]
    site_rows: list[dict] = []
    for path in paths:
        frame = pd.read_parquet(path, columns=["time", "latitude", "longitude", "chl", "flags"])
        same_grid = len(frame) == len(first)
        if not same_grid:
            masks = [
                site_buffer_mask(
                    frame["latitude"].to_numpy(),
                    frame["longitude"].to_numpy(),
                    lat=float(row.lat),
                    lon=float(row.lon),
                    buffer_deg=BUFFER_DEG,
                )
                for row in sites.itertuples(index=False)
            ]
        date = pd.to_datetime(frame["time"].iloc[0]).normalize()
        chl = frame["chl"].to_numpy()
        flags = frame["flags"].to_numpy()
        for site, mask in zip(sites.itertuples(index=False), masks, strict=True):
            stats = summarize_site_pixels(chl[mask], flags[mask])
            site_rows.append(
                {
                    "site_key": str(site.site_key),
                    "date": date,
                    "evento": site.evento,
                    "rol": site.rol,
                    "acs": site.acs,
                    "lat": float(site.lat),
                    "lon": float(site.lon),
                    **stats,
                }
            )
    out = pd.DataFrame(site_rows)
    out["log_chl"] = log_chlorophyll(out["chl_median"].to_numpy())
    return out


def build_site_month_300m(paths: list[str], sites: pd.DataFrame) -> pd.DataFrame:
    """Serie mensual por sitio desde las particiones 300 m por centro."""
    if not paths:
        raise FileNotFoundError("no hay particiones 300 m")
    by_site = {str(row.site_key): row for row in sites.itertuples(index=False)}
    rows: list[dict] = []
    for path in paths:
        frame = pd.read_parquet(
            path, columns=["time", "latitude", "longitude", "chl", "flags", "centro"]
        )
        key = str(frame["centro"].iloc[0])
        if key not in by_site:
            continue
        site = by_site[key]
        month_start = pd.to_datetime(frame["time"].iloc[0]).normalize().replace(day=1)
        stats = summarize_site_pixels(frame["chl"].to_numpy(), frame["flags"].to_numpy())
        rows.append(
            {
                "site_key": key,
                "month_start": month_start,
                "evento": site.evento,
                "rol": site.rol,
                "acs": site.acs,
                "lat": float(site.lat),
                "lon": float(site.lon),
                **stats,
            }
        )
    out = pd.DataFrame(rows)
    out["log_chl"] = log_chlorophyll(out["chl_median"].to_numpy())
    return out


def _save(df: pd.DataFrame, path: Path, label: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)
    print(f"{label}: {len(df)} filas -> {path}", flush=True)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sites", default="reports/spike/C4_sites.csv")
    parser.add_argument("--chl-300m", default="data/processed/chl_300m")
    parser.add_argument("--chl-4km", default="data/processed/chl_4km")
    parser.add_argument("--out-dir", default="data/processed")
    args = parser.parse_args(argv[1:])

    sites = _sitios(args.sites)
    out_dir = Path(args.out_dir)

    daily = build_site_daily_4km(_particiones_4km(args.chl_4km), sites)
    clim_daily = climatology_doy(
        daily,
        window=DAY_WINDOW,
        min_obs=MIN_OBS_DAILY,
        exclude_same_year=True,
    )
    daily = add_daily_anomaly(daily, clim_daily)
    weekly = weekly_anomalies(daily)
    metadata = sites[["site_key", "evento", "rol", "acs"]]
    weekly = weekly.merge(metadata, on="site_key", how="left", validate="m:1")

    monthly = build_site_month_300m(_particiones_300m(args.chl_300m), sites)
    clim_month = climatology_month(
        monthly,
        min_obs=MIN_OBS_MONTHLY,
        exclude_same_year=True,
    )
    monthly = add_monthly_anomaly(monthly, clim_month)
    monthly = monthly_anomalies(monthly)
    monthly = monthly.merge(metadata, on="site_key", how="left", validate="m:1")

    _save(daily, out_dir / "fact_site_day_4km.parquet", "site-day 4 km")
    _save(weekly, out_dir / "fact_anomaly_site_week.parquet", "anomalía semanal 4 km")
    _save(monthly, out_dir / "fact_anomaly_site_month.parquet", "anomalía mensual 300 m")
    _save(clim_daily, out_dir / "climatology_site_4km_daily.parquet", "climatología 4 km")
    _save(clim_month, out_dir / "climatology_site_300m_month.parquet", "climatología 300 m")

    print("resumen:", flush=True)
    print(weekly[["z_median", "coverage_frac"]].describe().to_string(), flush=True)
    print(monthly[["z", "coverage_frac"]].describe().to_string(), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
