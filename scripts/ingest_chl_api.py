#!/usr/bin/env python
"""Backfill 4 km MY por la API oficial de CMEMS (S2, E2.1).

Descarga un NetCDF mensual con el recorte 40–56°S / 66–78°O y lo convierte a
Parquet por día. Es ~4× más rápido que leer el zarr día a día. Requiere el
cliente ``copernicusmarine`` y credenciales CMEMS.

Uso::

    python scripts/ingest_chl_api.py --start 2016-01-01 --end 2026-12-06
"""

from __future__ import annotations

import argparse
import calendar
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime

import pandas as pd
import xarray as xr

from fan_risk.ingest.ingesta import (
    REGION_LAT,
    REGION_LON,
    a_dataframe,
    partition_path,
    write_parquet,
)

DATASET = "cmems_obs-oc_glo_bgc-plankton_my_l4-gapfree-multi-4km_P1D"
VERSION = "202611"
VARIABLES = ["CHL", "CHL_uncertainty", "flags"]


def _meses(inicio: date, fin: date) -> list[tuple[int, int]]:
    y, m = inicio.year, inicio.month
    salida = []
    while (y, m) <= (fin.year, fin.month):
        salida.append((y, m))
        m += 1
        if m == 13:
            y += 1
            m = 1
    return salida


def _dias_del_mes(anio: int, mes: int, inicio: date, fin: date) -> list[date]:
    desde = max(inicio, date(anio, mes, 1))
    ultimo = date(anio, mes, calendar.monthrange(anio, mes)[1])
    hasta = min(fin, ultimo)
    return list(pd.date_range(desde, hasta, freq="D").date)


def _faltan_dias(anio: int, mes: int, inicio: date, fin: date, out_dir: str) -> bool:
    return any(
        not partition_path(out_dir, d.year, d.month, day=d.day).exists()
        for d in _dias_del_mes(anio, mes, inicio, fin)
    )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, required=True)
    parser.add_argument("--out-dir", default="data/processed/chl_4km")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args(argv[1:])

    from copernicusmarine import subset

    ahora = datetime.now(UTC).isoformat()
    meses = _meses(args.start, args.end)

    def procesar(anio: int, mes: int) -> int:
        if not _faltan_dias(anio, mes, args.start, args.end, args.out_dir):
            return 0
        desde = max(args.start, date(anio, mes, 1))
        hasta = min(args.end, date(anio, mes, calendar.monthrange(anio, mes)[1]))
        with tempfile.TemporaryDirectory(prefix="chl4km_") as tmp:
            nc = f"chl4km_{anio:04d}{mes:02d}.nc"
            subset(
                dataset_id=DATASET,
                dataset_version=VERSION,
                variables=VARIABLES,
                minimum_longitude=REGION_LON[0],
                maximum_longitude=REGION_LON[1],
                minimum_latitude=REGION_LAT[0],
                maximum_latitude=REGION_LAT[1],
                start_datetime=desde.isoformat(),
                end_datetime=hasta.isoformat(),
                output_directory=tmp,
                output_filename=nc,
                overwrite=True,
                disable_progress_bar=True,
            )
            ds = xr.open_dataset(f"{tmp}/{nc}")
            df = a_dataframe(
                ds,
                dataset_id=f"{DATASET}_{VERSION}",
                version=VERSION,
                downloaded_at=ahora,
            )
            ds.close()
        df["_fecha"] = pd.to_datetime(df["time"]).dt.date
        for fecha, grupo in df.groupby("_fecha"):
            destino = partition_path(args.out_dir, fecha.year, fecha.month, day=fecha.day)
            write_parquet(grupo.drop(columns="_fecha"), destino)
        print(f"{anio:04d}-{mes:02d}: {len(df)} filas", flush=True)
        return len(df)

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        hechos = sum(ex.map(lambda m: procesar(*m), meses))

    print(f"filas escritas: {hechos}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
