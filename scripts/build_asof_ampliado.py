#!/usr/bin/env python
"""Construye las features as-of CHL 4 km de la evaluación ampliada.

Une los catálogos C4 original y ampliado, concatena la serie diaria 2011–2026 y
aplica ``asof_chl_4km_weekly`` con la latencia de 8 días y la ventana de 7 días
de ``config/asof_ampliado_v0.yaml``. No construye la serie diaria: esa viene de
``scripts/build_site_day_4km.py`` sobre los parquet de ``chl_4km`` y
``chl_4km_hist``.

Uso::

    PYTHONPATH=src .venv/bin/python scripts/build_asof_ampliado.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import yaml

from fan_risk.eval.asof import asof_chl_4km_weekly, weekly_issue_dates

ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config/asof_ampliado_v0.yaml"))
    parser.add_argument(
        "--daily", default=str(ROOT / "data/processed/fact_site_day_4km_ampliado.parquet")
    )
    parser.add_argument(
        "--daily-history",
        default=str(ROOT / "data/processed/fact_site_day_4km_ampliado_2011_2015.parquet"),
    )
    parser.add_argument(
        "--out",
        default=str(ROOT / "data/processed/backtest_asof_ampliado_chl_site_week.parquet"),
    )
    parser.add_argument(
        "--sites-out", default=str(ROOT / "data/processed/c4_sites_ampliado_union.csv")
    )
    parser.add_argument(
        "--sites-only",
        action="store_true",
        help="Solo escribe el catálogo de 156 sitios y no intenta leer la serie diaria.",
    )
    args = parser.parse_args(argv[1:])

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    sitios = pd.concat(
        [
            pd.read_csv(ROOT / cfg["sites"]["original"], dtype={"centro": str}),
            pd.read_csv(ROOT / cfg["sites"]["ampliado"], dtype={"centro": str}),
        ],
        ignore_index=True,
    )
    if sitios["centro"].duplicated().any():
        raise ValueError("hay centros repetidos entre el C4 original y el ampliado")
    Path(args.sites_out).parent.mkdir(parents=True, exist_ok=True)
    sitios.to_csv(args.sites_out, index=False)
    if args.sites_only:
        print(f"catálogo de sitios: {len(sitios)} filas -> {args.sites_out}")
        return 0

    daily = pd.concat(
        [pd.read_parquet(args.daily_history), pd.read_parquet(args.daily)],
        ignore_index=True,
    )
    daily = daily.drop_duplicates(["site_key", "date"]).sort_values(
        ["site_key", "date"], kind="stable"
    )
    issues = weekly_issue_dates(
        cfg["issue_period"][0], cfg["issue_period"][1], weekday=int(cfg["issue_weekday"])
    )
    features = asof_chl_4km_weekly(
        daily,
        issues,
        latency_days=int(cfg["latency_days"]["chl_4km"]),
        window_days=int(cfg["window_days"]),
    )
    features["site_key"] = features["site_key"].astype(str)
    features["week_start"] = pd.to_datetime(features["week_start"])
    features.to_parquet(args.out, index=False)
    print(
        f"features ampliadas: {len(features)} filas, {features['site_key'].nunique()} sitios, "
        f"{features['week_start'].nunique()} emisiones -> {args.out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
