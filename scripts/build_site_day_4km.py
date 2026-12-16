#!/usr/bin/env python
"""Construye la serie diaria 4 km por sitio desde particiones regionales.

Sirve para históricos previos a 2016 sin recomputar climatologías ni reescribir
`fact_site_day_4km.parquet`. Uso::

    PYTHONPATH=src .venv/bin/python scripts/build_site_day_4km.py \
        --partitions-dir data/processed/chl_4km_hist \
        --start 2011-01-01 --end 2015-12-31 \
        --out data/processed/fact_site_day_4km_2011_2015.parquet
"""

from __future__ import annotations

import argparse
import glob
import sys
from datetime import date
from pathlib import Path

import pandas as pd

from fan_risk.features.site_series import build_site_daily_4km, site_metadata


def _fecha_de_path(path: str) -> date:
    year = int(path.split("year=")[1].split("/")[0])
    month = int(path.split("month=")[1].split("/")[0])
    day = int(path.split("day=")[1].split("/")[0])
    return date(year, month, day)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--partitions-dir", default="data/processed/chl_4km_hist")
    parser.add_argument("--sites", default="reports/spike/C4_sites.csv")
    parser.add_argument("--start", type=date.fromisoformat)
    parser.add_argument("--end", type=date.fromisoformat)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv[1:])

    paths = sorted(glob.glob(f"{args.partitions_dir}/year=*/month=*/day=*/part-0.parquet"))
    if args.start or args.end:
        paths = [
            p
            for p in paths
            if (args.start is None or _fecha_de_path(p) >= args.start)
            and (args.end is None or _fecha_de_path(p) <= args.end)
        ]
    if not paths:
        raise FileNotFoundError("no hay particiones 4 km en el rango pedido")
    sites = site_metadata(pd.read_csv(args.sites))
    daily = build_site_daily_4km(paths, sites)
    destino = Path(args.out)
    destino.parent.mkdir(parents=True, exist_ok=True)
    daily.to_parquet(destino, index=False)
    print(
        f"4 km por sitio: {len(daily)} filas, {daily['date'].nunique()} días "
        f"({daily['date'].min().date()} → {daily['date'].max().date()}) -> {destino}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
