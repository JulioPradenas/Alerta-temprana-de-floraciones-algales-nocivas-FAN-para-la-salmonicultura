#!/usr/bin/env python
"""Construye la serie sitio-día de física GLORYS/PHY (S3, E3.2).

Lee los Parquet mensuales ya ingestados y extrae el píxel oceánico válido más
cercano a cada centro C4. No descarga ni imputa; si no hay píxel dentro del
radio, la fila queda sin física y con la distancia reportada.

Uso::

    PYTHONPATH=src .venv/bin/python scripts/build_physical.py
"""

from __future__ import annotations

import argparse
import glob
import sys
from pathlib import Path

import pandas as pd

from fan_risk.features.physical import physical_site_day_from_frame
from fan_risk.features.site_series import site_metadata


def _sitios(path: str) -> pd.DataFrame:
    sites = site_metadata(pd.read_csv(path))
    return sites[["site_key", "lat", "lon"]]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sites", default="reports/spike/C4_sites.csv")
    parser.add_argument("--glorys-dir", default="data/processed/phy_glorys")
    parser.add_argument("--phy-dir", default="data/processed/phy_anfc")
    parser.add_argument("--out-dir", default="data/processed")
    args = parser.parse_args(argv[1:])

    sites = _sitios(args.sites)
    out_dir = Path(args.out_dir)
    frames: list[pd.DataFrame] = []
    for source, base in (("glorys", args.glorys_dir), ("phy", args.phy_dir)):
        paths = sorted(glob.glob(f"{base}/year=*/month=*/part-0.parquet"))
        for path in paths:
            frame = pd.read_parquet(path)
            out = physical_site_day_from_frame(frame, sites)
            out["source"] = source
            frames.append(out)
            print(f"{source} {path}: {len(out)} sitios-día", flush=True)
    if not frames:
        raise FileNotFoundError("no hay particiones físicas")
    combined = pd.concat(frames, ignore_index=True)
    # GLORYS es la base histórica; PHY solo se usa cuando GLORYS no tiene la
    # misma fecha para el sitio (el producto operacional tiene más lag/otro
    # ciclo de reprocesamiento).
    combined["_priority"] = combined["source"].map({"glorys": 0, "phy": 1}).fillna(9)
    combined = (
        combined.sort_values(["site_key", "date", "_priority"], kind="stable")
        .drop_duplicates(["site_key", "date"], keep="first")
        .drop(columns="_priority")
        .reset_index(drop=True)
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    destino = out_dir / "fact_physical_site_day.parquet"
    combined.to_parquet(destino, index=False)
    print(f"serie física: {len(combined)} filas -> {destino}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
