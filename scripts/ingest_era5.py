#!/usr/bin/env python
"""Ingesta ERA5 diaria (viento, T2m, radiación, lluvia) a Parquet (S2, E2.4).

Uso::

    python scripts/ingest_era5.py --months 2021-04
    python scripts/ingest_era5.py --years 2016 2017

Usa el dataset ``derived-era5-single-levels-daily-statistics``: una petición
``daily_mean`` para viento/T2m y otra ``daily_sum`` para radiación/lluvia. El
recorte es 40–56°S / 66–78°O y se escribe por año/mes. Requiere ``cdsapi`` y
la API key configurada en ``~/.cdsapirc``. La cola del CDS puede tardar.

Con ``--years`` se pide el año en bloques de como máximo 4 meses (una petición
por bloque y estadístico): el coste de 4 meses es 363 de un límite de 400, así
que un año completo se rechaza por coste. El resultado de cada bloque se
reparte en los Parquet mensuales que falten. El CDS admite como máximo 2
peticiones en cola por usuario y dataset; por eso se usan como máximo 2
trabajadores y se reintenta con espera si la cola rechaza una petición.

Si el DNS local no resuelve ``cds.climate.copernicus.eu`` (fallo intermitente
del resolutor), se intenta el balanceador conocido con un parche en proceso de
``socket.getaddrinfo``. No modifica el sistema; se puede fijar otra IP con
``CDS_FALLBACK_IP``.

CDS puede devolver el resultado como un ZIP con un NetCDF por variable (en
lugar de un NetCDF único) cuando ``download_format`` no está soportado. El
script detecta y desempaqueta ambos formatos.
"""

from __future__ import annotations

import argparse
import io
import os
import socket
import sys
import tempfile
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import xarray as xr

DATASET = "derived-era5-single-levels-daily-statistics"
HOST = "cds.climate.copernicus.eu"
VAR_MEAN = ["10m_u_component_of_wind", "10m_v_component_of_wind", "2m_temperature"]
VAR_SUM = ["surface_solar_radiation_downwards", "total_precipitation"]
AREA = [-40, -78, -56, -66]  # N, W, S, E

#: Límite vigente de CDS: 2 peticiones en cola por usuario y dataset.
MAX_INFLIGHT = 2
#: Bloque máximo de meses por petición: coste 363 < límite 400.
MAX_MESES_POR_PETICION = 4
#: Reintentos ante rechazo temporal de la cola de CDS.
REINTENTOS = 8

#: IP conocida del balanceador (verificada 2026-12-16). Solo se usa si el DNS
#: local falla; se puede sobrescribir con la variable CDS_FALLBACK_IP.
FALLBACK_IP = os.environ.get("CDS_FALLBACK_IP", "136.156.139.54")


def _instalar_fallback_dns() -> None:
    """Si el DNS local falla para el host del CDS, resuelve a la IP conocida."""
    original = socket.getaddrinfo

    def getaddrinfo(host, *args, **kwargs):
        try:
            return original(host, *args, **kwargs)
        except OSError:
            if host == HOST:
                return original(FALLBACK_IP, *args, **kwargs)
            raise

    socket.getaddrinfo = getaddrinfo


def _req(anio: int, mes: int, variables: list[str], estadistico: str) -> dict:
    import calendar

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


def _req_bloque(anio: int, meses: list[int], variables: list[str], estadistico: str) -> dict:
    """Pedido de un bloque de meses (día 01–31; el CDS valida el calendario)."""
    return {
        "product_type": ["reanalysis"],
        "variable": variables,
        "year": [str(anio)],
        "month": [f"{m:02d}" for m in meses],
        "day": [f"{d:02d}" for d in range(1, 32)],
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


def _renombrar(df: pd.DataFrame) -> pd.DataFrame:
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
    return df


def _retrieve_con_reintentos(cliente, request: dict, destino: Path) -> None:
    for intento in range(1, REINTENTOS + 1):
        try:
            cliente.retrieve(DATASET, request, str(destino))
            return
        except Exception as exc:  # noqa: BLE001 - la cola devuelve HTTPError 400
            mensaje = str(exc)
            transitorio = "queued requests" in mensaje or "has been reached" in mensaje
            if not transitorio or intento == REINTENTOS:
                raise
            espera = min(30 * intento, 180)
            print(f"cola CDS llena, reintento {intento}/{REINTENTOS} en {espera}s", flush=True)
            time.sleep(espera)


def _escribir_mes(df: pd.DataFrame, anio: int, mes_num: int, out_dir: Path, ahora: str) -> int:
    """Escribe el Parquet mensual a partir del DataFrame del bloque."""
    d = df[(df["time"].dt.year == anio) & (df["time"].dt.month == mes_num)].copy()
    if d.empty:
        return 0
    d["downloaded_at"] = ahora
    destino = out_dir / f"year={anio:04d}" / f"month={mes_num:02d}" / "part-0.parquet"
    destino.parent.mkdir(parents=True, exist_ok=True)
    d.to_parquet(destino, index=False)
    return len(d)


def _ingestar_mes(
    cliente, anio: int, mes_num: int, out_dir: Path, ahora: str, *, force: bool = False
) -> int:
    out_dir = Path(out_dir) / f"year={anio:04d}" / f"month={mes_num:02d}"
    destino = out_dir / "part-0.parquet"
    if destino.exists() and not force:
        print(f"{anio:04d}-{mes_num:02d}: ya existe", flush=True)
        return 0
    partes = []
    with tempfile.TemporaryDirectory(prefix="era5_") as tmp:
        pedidos = [
            ("mean", VAR_MEAN, "daily_mean"),
            ("sum", VAR_SUM, "daily_sum"),
        ]
        for etiqueta, variables, estadistico in pedidos:
            nc = Path(tmp) / f"era5_{anio:04d}{mes_num:02d}_{etiqueta}.nc"
            _retrieve_con_reintentos(cliente, _req(anio, mes_num, variables, estadistico), nc)
            ds = _normalizar(_abrir_resultado(nc))
            partes.append(ds)
        merged = xr.merge(partes, compat="override")
        df = merged.to_dataframe().reset_index()
        merged.close()
        for ds in partes:
            ds.close()
    df = _renombrar(df)
    df["downloaded_at"] = ahora
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_parquet(destino, index=False)
    print(f"{anio:04d}-{mes_num:02d}: {len(df)} filas", flush=True)
    return len(df)


def _bloques(meses: list[int], tam: int = MAX_MESES_POR_PETICION) -> list[list[int]]:
    return [meses[i : i + tam] for i in range(0, len(meses), tam)]


def _ingestar_anio(
    cliente, anio: int, meses: list[int], out_dir: Path, ahora: str, *, force: bool = False
) -> int:
    """Pide el año en bloques de hasta 4 meses (2 peticiones por bloque)."""
    pendientes = [
        m
        for m in meses
        if force
        or not (Path(out_dir) / f"year={anio:04d}" / f"month={m:02d}" / "part-0.parquet").exists()
    ]
    if not pendientes:
        print(f"{anio:04d}: todos los meses existen", flush=True)
        return 0
    total = 0
    for bloque in _bloques(pendientes):
        etiqueta_b = "_".join(f"{m:02d}" for m in bloque)
        partes = []
        with tempfile.TemporaryDirectory(prefix=f"era5_{anio}_{etiqueta_b}_") as tmp:
            pedidos = [
                ("mean", VAR_MEAN, "daily_mean"),
                ("sum", VAR_SUM, "daily_sum"),
            ]
            for etiqueta, variables, estadistico in pedidos:
                nc = Path(tmp) / f"era5_{anio:04d}_{etiqueta_b}_{etiqueta}.nc"
                _retrieve_con_reintentos(
                    cliente, _req_bloque(anio, bloque, variables, estadistico), nc
                )
                ds = _normalizar(_abrir_resultado(nc))
                partes.append(ds)
            merged = xr.merge(partes, compat="override")
            df = merged.to_dataframe().reset_index()
            merged.close()
            for ds in partes:
                ds.close()
        df = _renombrar(df)
        for mes_num in bloque:
            n = _escribir_mes(df, anio, mes_num, Path(out_dir), ahora)
            total += n
            print(f"{anio:04d}-{mes_num:02d}: {n} filas", flush=True)
    return total


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--months", nargs="+", help="YYYY-MM ...")
    parser.add_argument("--years", nargs="+", type=int, help="años completos (bloques de 4 meses)")
    parser.add_argument("--out-dir", default="data/processed/era5")
    parser.add_argument("--workers", type=int, default=MAX_INFLIGHT)
    parser.add_argument(
        "--force",
        action="store_true",
        help="reecribe meses ya presentes (p. ej. para reemplazar el respaldo Open-Meteo por CDS)",
    )
    args = parser.parse_args(argv[1:])
    if not args.months and not args.years:
        parser.error("indica --months y/o --years")

    _instalar_fallback_dns()
    import cdsapi

    ahora = datetime.now(UTC).isoformat()
    total = 0
    if args.months:
        cliente = cdsapi.Client()
        for mes in args.months:
            anio, mes_num = (int(x) for x in mes.split("-"))
            total += _ingestar_mes(
                cliente, anio, mes_num, Path(args.out_dir), ahora, force=args.force
            )
    if args.years:

        def trabajo(anio: int) -> int:
            meses = list(range(1, 13))
            if anio == 2026:
                meses = list(range(1, 11))  # disponible hasta 2026-10
            return _ingestar_anio(
                cdsapi.Client(), anio, meses, Path(args.out_dir), ahora, force=args.force
            )

        with ThreadPoolExecutor(max_workers=max(1, min(args.workers, MAX_INFLIGHT))) as ex:
            for n in ex.map(trabajo, sorted(args.years)):
                total += n
    print(f"filas escritas: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
