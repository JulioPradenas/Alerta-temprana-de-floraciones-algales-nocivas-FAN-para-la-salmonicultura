#!/usr/bin/env python
"""Ingesta ERA5 diaria (viento, T2m, radiación, lluvia) a Parquet (S2, E2.4).

Uso::

    python scripts/ingest_era5.py --months 2021-04

Usa el dataset ``derived-era5-single-levels-daily-statistics``: una petición
``daily_mean`` para viento/T2m y otra ``daily_sum`` para radiación/lluvia. El
recorte es 40–56°S / 66–78°O y se escribe por año/mes. Requiere ``cdsapi`` y
la API key configurada en ``~/.cdsapirc``. La cola del CDS puede tardar.

CDS puede devolver el resultado como un ZIP con un NetCDF por variable (en
lugar de un NetCDF único) cuando ``download_format`` no está soportado. El
script detecta y desempaqueta ambos formatos.
"""

from __future__ import annotations

import argparse
import calendar
import io
import sys
import tempfile
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import xarray as xr

DATASET = "derived-era5-single-levels-daily-statistics"
VAR_MEAN = ["10m_u_component_of_wind", "10m_v_component_of_wind", "2m_temperature"]
VAR_SUM = ["surface_solar_radiation_downwards", "total_precipitation"]
AREA = [-40, -78, -56, -66]  # N, W, S, E


def _req(anio: int, mes: int, variables: list[str], estadistico: str) -> dict:
    return {
        "product_type": ["reanalysis"],
        "variable": variables,
        "year": [str(anio)],
        "month": [f"{mes:02d}"],
        "day": [f"{d:02d}" for d in range(1, calendar.monthrange(anio, mes)[1] + 1)],
        "daily_statistic": estadistico,
        "time_zone": "utc+00:00",
        "frequency": "1_hourly",
        "area": AREA,
        "data_format": "netcdf",
        "download_format": "unarchived",
    }


def _normalizar(ds: xr.Dataset) -> xr.Dataset:
    if "valid_time" in ds.coords or "valid_time" in ds.dims:
        ds = ds.rename({"valid_time": "time"})
    for nombre in ("number", "expver"):
        if nombre in ds.dims:
            ds = ds.isel({nombre: 0})
        if nombre in ds.coords or nombre in ds.data_vars:
            ds = ds.drop_vars(nombre)
    return ds


def _abrir_resultado(path: str | Path) -> xr.Dataset:
    """Abre el resultado de CDS: NetCDF único o ZIP con varios NetCDF."""
    ruta = Path(path)
    if not zipfile.is_zipfile(ruta):
        return xr.open_dataset(ruta, engine="h5netcdf")

    partes: list[xr.Dataset] = []
    with zipfile.ZipFile(ruta) as z:
        for nombre in z.namelist():
            if nombre.lower().endswith((".nc", ".nc4")):
                partes.append(xr.open_dataset(io.BytesIO(z.read(nombre)), engine="h5netcdf"))
    if not partes:
        raise ValueError(f"el ZIP {ruta} no contiene archivos NetCDF")
    merged = xr.merge(partes, compat="override")
    # Cargar en memoria antes de cerrar los datasets abiertos sobre BytesIO.
    merged.load()
    for ds in partes:
        ds.close()
    return merged


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--months", nargs="+", required=True, help="YYYY-MM ...")
    parser.add_argument("--out-dir", default="data/processed/era5")
    args = parser.parse_args(argv[1:])

    import cdsapi

    cliente = cdsapi.Client()
    ahora = datetime.now(UTC).isoformat()
    hechos = 0
    for mes in args.months:
        anio, mes_num = (int(x) for x in mes.split("-"))
        out_dir = Path(args.out_dir) / f"year={anio:04d}" / f"month={mes_num:02d}"
        destino = out_dir / "part-0.parquet"
        if destino.exists():
            print(f"{mes}: ya existe", flush=True)
            continue
        partes = []
        with tempfile.TemporaryDirectory(prefix="era5_") as tmp:
            pedidos = [
                ("mean", VAR_MEAN, "daily_mean"),
                ("sum", VAR_SUM, "daily_sum"),
            ]
            for etiqueta, variables, estadistico in pedidos:
                nc = Path(tmp) / f"era5_{anio:04d}{mes_num:02d}_{etiqueta}.nc"
                cliente.retrieve(
                    DATASET,
                    _req(anio, mes_num, variables, estadistico),
                    str(nc),
                )
                ds = _normalizar(_abrir_resultado(nc))
                partes.append(ds)
            merged = xr.merge(partes, compat="override")
            df = merged.to_dataframe().reset_index()
            merged.close()
            for ds in partes:
                ds.close()
        df = df.rename(
            columns={
                "10m_u_component_of_wind": "u10",
                "10m_v_component_of_wind": "v10",
                "2m_temperature": "t2m",
                "surface_solar_radiation_downwards": "ssrd",
                "total_precipitation": "tp",
            }
        )
        df["time"] = pd.to_datetime(df["time"])
        df["asset"] = "ERA5"
        df["version"] = "cds"
        df["downloaded_at"] = ahora
        out_dir.mkdir(parents=True, exist_ok=True)
        df.to_parquet(destino, index=False)
        hechos += 1
        print(f"{mes}: {len(df)} filas", flush=True)

    print(f"meses escritos: {hechos}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
