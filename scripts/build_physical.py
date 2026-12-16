#!/usr/bin/env python
"""Construye la serie sitio-día de física GLORYS/PHY con estratificación (S3, E3.2).

Lee los Parquet mensuales ya ingestados de superficie (0,5 m) y de ~21,6 m
(20 m), extrae para cada centro C4 el píxel oceánico válido más cercano y
calcula ``stratification_dt`` (ΔT 0–20 m) y ``stratification_drho`` (Δdensidad
potencial EOS-80 0–20 m). No descarga ni imputa; si no hay píxel dentro del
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

from fan_risk.features.physical import (
    physical_profile_site_day,
    physical_site_day_from_frame,
)
from fan_risk.features.site_series import site_metadata


def _sitios(path: str) -> pd.DataFrame:
    sites = site_metadata(pd.read_csv(path))
    return sites[["site_key", "lat", "lon"]]


def _leer_carpeta(base: str) -> dict[tuple[str, str], pd.DataFrame]:
    """Lee las particiones mensuales y las indexa por (year, month)."""
    out: dict[tuple[str, str], pd.DataFrame] = {}
    for path in sorted(glob.glob(f"{base}/year=*/month=*/part-0.parquet")):
        year = path.split("year=")[1].split("/")[0]
        month = path.split("month=")[1].split("/")[0]
        out[(year, month)] = pd.read_parquet(path)
    return out


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sites", default="reports/spike/C4_sites.csv")
    parser.add_argument("--glorys-dir", default="data/processed/phy_glorys")
    parser.add_argument("--phy-dir", default="data/processed/phy_anfc")
    parser.add_argument("--glorys-20m-dir", default="data/processed/phy_glorys_20m")
    parser.add_argument("--phy-20m-dir", default="data/processed/phy_anfc_20m")
    parser.add_argument("--out-dir", default="data/processed")
    parser.add_argument(
        "--sin-20m",
        action="store_true",
        help="Solo superficie (compatibilidad); no calcula estratificación",
    )
    args = parser.parse_args(argv[1:])

    sites = _sitios(args.sites)
    out_dir = Path(args.out_dir)
    frames: list[pd.DataFrame] = []
    for source, base, base20 in (
        ("glorys", args.glorys_dir, args.glorys_20m_dir),
        ("phy", args.phy_dir, args.phy_20m_dir),
    ):
        surfs = _leer_carpeta(base)
        if not surfs:
            continue
        profs = {} if args.sin_20m else _leer_carpeta(base20)
        for clave, surf in sorted(surfs.items()):
            if clave in profs:
                out = physical_profile_site_day(surf, profs[clave], sites)
                print(f"{source} {clave[0]}-{clave[1]}: {len(out)} sitios-día (20 m)", flush=True)
            else:
                out = physical_site_day_from_frame(surf, sites)
                for col in (
                    "thetao_20m",
                    "so_20m",
                    "stratification_dt",
                    "stratification_drho",
                    "physics_distance_20m_deg",
                ):
                    out[col] = float("nan")
                out["stratification_available"] = False
                print(
                    f"{source} {clave[0]}-{clave[1]}: {len(out)} sitios-día (sin 20 m)", flush=True
                )
            out["source"] = source
            frames.append(out)
        if not args.sin_20m:
            faltan = sorted(set(profs) - set(surfs))
            for clave in faltan:
                print(f"{source} 20 m {clave[0]}-{clave[1]}: sin superficie, se omite", flush=True)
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
    n_estrat = int(
        combined.get("stratification_available", pd.Series(dtype=bool)).fillna(False).sum()
    )
    print(
        f"serie física: {len(combined)} filas, {n_estrat} con estratificación -> {destino}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
