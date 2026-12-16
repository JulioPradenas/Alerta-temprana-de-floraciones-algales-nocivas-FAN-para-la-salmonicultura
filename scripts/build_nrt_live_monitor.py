#!/usr/bin/env python
"""Construye el corte operativo del monitor con CHL 4 km NRT (latencia ~2 días).

El backtest histórico sigue usando MY 4 km (latencia ~8 días). Para el corte vivo
se usa NRT cuando hay datos recientes, con la misma anomalía robusta y climatología
de años anteriores. No es una alerta temprana ni un pronóstico.

Uso::

    PYTHONPATH=src .venv/bin/python scripts/build_nrt_live_monitor.py

Requiere:
- ``data/processed/fact_site_day_nrt_4km.parquet`` (se construye con
  ``build_site_day_4km.py`` desde ``data/processed/chl_nrt_4km``);
- ``data/processed/fact_site_day_4km.parquet`` y la historia 2011–2015;
- ``data/processed/backtest_asof_site_week.parquet`` para el contexto ERA5/física.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from fan_risk.eval.asof import asof_chl_4km_weekly, weekly_issue_dates
from fan_risk.features.site_series import site_metadata

CONTEXT_COLS = (
    "cutoff_era5",
    "cutoff_physical",
    "wind_z",
    "ssrd_z",
    "tp7d_z",
    "stratification_z",
    "era5_available",
    "stratification_available",
    "era5_distance_deg",
    "physics_distance_20m_deg",
)


def _latest_issue(nrt_dates: pd.Series, latency_days: int) -> pd.Timestamp:
    """Último lunes cuya ventana (emisión - latencia) ya está cubierta por NRT."""
    max_date = pd.to_datetime(nrt_dates).max().normalize()
    candidate = max_date + pd.Timedelta(days=latency_days)
    return candidate - pd.Timedelta(days=int(candidate.weekday()))


def _persistencia_semanal(weekly: pd.DataFrame) -> pd.DataFrame:
    """Semanas consecutivas con z_chl ≥ 2 y cobertura ≥ 0,15 por sitio."""
    weekly = weekly.sort_values(["site_key", "week_start"], kind="stable")
    filas: list[dict] = []
    for site, group in weekly.groupby("site_key", sort=False):
        racha = 0
        for row in group.itertuples(index=False):
            ok = (
                pd.notna(row.z_chl)
                and pd.notna(row.coverage_frac)
                and float(row.coverage_frac) >= 0.15
                and float(row.z_chl) >= 2.0
            )
            racha = racha + 1 if ok else 0
            filas.append(
                {
                    "site_key": str(site),
                    "week_start": row.week_start,
                    "persistencia_chl": racha,
                }
            )
    return pd.DataFrame(filas)


def _contexto_actual(asof: pd.DataFrame, latest_issue: pd.Timestamp) -> pd.DataFrame:
    """Toma el último contexto as-of disponible por sitio, sin usar el futuro."""
    data = asof.copy()
    data["week_start"] = pd.to_datetime(data["week_start"])
    data = data.loc[data["week_start"].le(latest_issue)]
    if data.empty:
        return pd.DataFrame(columns=["site_key", *CONTEXT_COLS])
    cols = ["site_key", *[c for c in CONTEXT_COLS if c in data.columns]]
    context = data.sort_values(["site_key", "week_start"], kind="stable").groupby(
        "site_key", sort=False
    )
    return context.tail(1)[cols].reset_index(drop=True)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nrt-daily", default="data/processed/fact_site_day_nrt_4km.parquet")
    parser.add_argument("--my-daily", default="data/processed/fact_site_day_4km.parquet")
    parser.add_argument("--history", default="data/processed/fact_site_day_4km_2011_2015.parquet")
    parser.add_argument("--asof", default="data/processed/backtest_asof_site_week.parquet")
    parser.add_argument("--sites", default="reports/spike/C4_sites.csv")
    parser.add_argument("--out", default="data/processed/monitor_live_nrt_site_week.parquet")
    parser.add_argument("--latency-days", type=int, default=2)
    parser.add_argument("--weeks", type=int, default=3)
    args = parser.parse_args(argv[1:])

    nrt = pd.read_parquet(args.nrt_daily)
    my = pd.read_parquet(args.my_daily)
    history = pd.read_parquet(args.history)
    asof = pd.read_parquet(args.asof)
    sites = site_metadata(pd.read_csv(args.sites))
    for frame in (nrt, my, history):
        frame["date"] = pd.to_datetime(frame["date"]).dt.normalize()

    latest_issue = _latest_issue(nrt["date"], args.latency_days)
    issues = weekly_issue_dates(
        latest_issue - pd.Timedelta(weeks=args.weeks - 1), latest_issue, weekday=0
    )
    # Usa NRT para todo el tramo NRT y MY para el pasado; la climatología solo
    # usa años anteriores al año del valor (as-of).
    nrt_min = nrt["date"].min()
    daily = pd.concat([history, my.loc[my["date"] < nrt_min], nrt], ignore_index=True).sort_values(
        ["site_key", "date"], kind="stable"
    )
    weekly = asof_chl_4km_weekly(
        daily,
        issues,
        latency_days=args.latency_days,
        window_days=7,
    )
    weekly["week_start"] = pd.to_datetime(weekly["week_start"])
    weekly = weekly.merge(_persistencia_semanal(weekly), on=["site_key", "week_start"], how="left")
    latest = weekly.loc[weekly["week_start"].eq(latest_issue)].copy()
    if latest.empty:
        raise ValueError(f"no hay corte NRT para {latest_issue.date()}")
    site_cols = ["site_key", "evento", "rol", "acs"]
    latest = latest.merge(sites[site_cols], on="site_key", how="left", validate="m:1")
    context = _contexto_actual(asof, latest_issue)
    latest = latest.merge(context, on="site_key", how="left", validate="m:1")
    latest["source_chl"] = "nrt_4km"
    latest = latest.sort_values(
        ["estado" if "estado" in latest.columns else "site_key", "site_key"],
        kind="stable",
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    latest.to_parquet(out, index=False)
    print(
        f"NRT live: emisión {latest_issue.date()}, cutoff "
        f"{pd.to_datetime(latest['cutoff_chl_4km']).max().date()}, "
        f"{len(latest)} sitios -> {out}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
