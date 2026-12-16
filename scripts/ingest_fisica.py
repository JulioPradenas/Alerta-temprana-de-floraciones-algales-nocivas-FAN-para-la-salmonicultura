#!/usr/bin/env python
"""Ingesta piloto GLORYS12V1 / PHY a Parquet mensual (S2, E2.3).

Uso::

    python scripts/ingest_fisica.py glorys --months 2021-04
    python scripts/ingest_fisica.py phy --months 2026-10
    python scripts/ingest_fisica.py glorys --months 2021-04 --depth 20m

Descarga SST, salinidad, MLD y corrientes superficiales con
``copernicusmarine.subset`` y convierte cada mes a Parquet. Requiere el cliente
``copernicusmarine`` y credenciales CMEMS.

Con ``--depth 20m`` descarga toda la columna a ~21,6 m (el nivel GLORYS/PHY
más cercano a 20 m) para calcular la estratificación; las capas se guardan en
``<carpeta>_20m`` para no mezclar niveles en la extracción de superficie.
"""

from __future__ import annotations

import argparse
import calendar
import sys
import tempfile
from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd
import xarray as xr

PRODUCTOS = {
    "glorys": {
        "asset": "GLOBAL_MULTIYEAR_PHY_001_030",
        "version": "202311",
        "carpeta": "phy_glorys",
        "descargas": [
            {
                "dataset_id": "cmems_mod_glo_phy_my_0.083deg_P1D-m",
                "variables": ["thetao", "so", "uo", "vo", "mlotst"],
            }
        ],
    },
    "phy": {
        "asset": "GLOBAL_ANALYSISFORECAST_PHY_001_024",
        "version": "202406",
        "carpeta": "phy_anfc",
        "descargas": [
            {
                "dataset_id": "cmems_mod_glo_phy-thetao_anfc_0.083deg_P1D-m",
                "variables": ["thetao"],
            },
            {
                "dataset_id": "cmems_mod_glo_phy-so_anfc_0.083deg_P1D-m",
                "variables": ["so"],
            },
            {
                "dataset_id": "cmems_mod_glo_phy-cur_anfc_0.083deg_P1D-m",
                "variables": ["uo", "vo"],
            },
            {
                "dataset_id": "cmems_mod_glo_phy_anfc_0.083deg_P1D-m",
                "variables": ["mlotst"],
            },
        ],
    },
}


DEPTHS = {
    "surface": {"min": 0.5, "max": 0.5, "suffix": ""},
    "20m": {"min": 21.5, "max": 21.7, "suffix": "_20m"},
}


def _rango_mes(mes: str) -> tuple[date, date]:
    anio, mes_num = (int(x) for x in mes.split("-"))
    inicio = date(anio, mes_num, 1)
    fin = date(anio, mes_num, calendar.monthrange(anio, mes_num)[1])
    return inicio, fin


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("producto", choices=sorted(PRODUCTOS))
    parser.add_argument("--months", nargs="+", required=True, help="YYYY-MM ...")
    parser.add_argument(
        "--depth",
        choices=sorted(DEPTHS),
        default="surface",
        help="Perfil vertical: surface (0,5 m) o 20m (~21,6 m para estratificación)",
    )
    parser.add_argument("--out-dir", default="data/processed")
    args = parser.parse_args(argv[1:])

    from copernicusmarine import subset

    cfg = PRODUCTOS[args.producto]
    perfil = DEPTHS[args.depth]
    ahora = datetime.now(UTC).isoformat()
    hechos = 0
    for mes in args.months:
        anio, mes_num = (int(x) for x in mes.split("-"))
        carpeta = f"{cfg['carpeta']}{perfil['suffix']}"
        out_dir = Path(args.out_dir) / carpeta / f"year={anio:04d}" / f"month={mes_num:02d}"
        destino = out_dir / "part-0.parquet"
        if destino.exists():
            print(f"{mes}: ya existe", flush=True)
            continue
        inicio, fin = _rango_mes(mes)
        partes = []
        with tempfile.TemporaryDirectory(prefix=f"{args.producto}_") as tmp:
            for i, descarga in enumerate(cfg["descargas"]):
                nc = f"{args.producto}_{anio:04d}{mes_num:02d}_{i}.nc"
                subset(
                    dataset_id=descarga["dataset_id"],
                    dataset_version=cfg["version"],
                    variables=descarga["variables"],
                    minimum_longitude=-78,
                    maximum_longitude=-66,
                    minimum_latitude=-56,
                    maximum_latitude=-40,
                    minimum_depth=perfil["min"],
                    maximum_depth=perfil["max"],
                    start_datetime=inicio.isoformat(),
                    end_datetime=fin.isoformat(),
                    output_directory=tmp,
                    output_filename=nc,
                    overwrite=True,
                    disable_progress_bar=True,
                    coordinates_selection_method="nearest",
                )
                ds = xr.open_dataset(f"{tmp}/{nc}")
                if "depth" in ds.dims:
                    ds = ds.isel(depth=0).drop_vars("depth")
                partes.append(ds)
            merged = xr.merge(partes, compat="override")
            df = merged.to_dataframe().reset_index()
            merged.close()
        if "depth" in df.columns:
            df = df.drop(columns="depth")
        df["time"] = pd.to_datetime(df["time"])
        df["asset"] = cfg["asset"]
        df["version"] = cfg["version"]
        df["downloaded_at"] = ahora
        out_dir.mkdir(parents=True, exist_ok=True)
        df.to_parquet(destino, index=False)
        hechos += 1
        print(f"{mes}: {len(df)} filas", flush=True)

    print(f"meses escritos: {hechos}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
