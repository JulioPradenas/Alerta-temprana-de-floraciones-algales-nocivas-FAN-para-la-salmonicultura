"""Ingesta de CHL desde los zarr de Copernicus a Parquet particionado (S2).

Dos productos:

- **MY 4 km diario** (``..._my_l4-gapfree-multi-4km_P1D_202611``): se recorta
  la región 40–56°S / 66–78°O y se escribe una fila por píxel-día, particionada
  por año/mes/día.
- **MY 300 m mensual** (``..._olci-300m_P1M_202211``): por volumen no se guarda
  el recorte regional completo; se guardan buffers de ±0,05° (~5 km) alrededor
  de los centros del catálogo C4, particionados por año/mes/sitio.

Los nombres de columna son estables: ``time``, ``latitude``, ``longitude``,
``chl``, ``chl_uncertainty``, ``flags``, ``dataset_id``, ``version``,
``downloaded_at`` y, para 300 m, ``centro``.

La red se importa de forma lazy a través de :mod:`fan_risk.ingest.copernicus`;
este módulo se puede importar sin ``xarray``/``s3fs`` (CI).
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pandas as pd

from fan_risk.ingest.copernicus import (
    DATASET_MY_DIARIO,
    DATASET_NRT_DIARIO,
    PRODUCT_ID,
    PRODUCT_ID_NRT,
    open_asset,
)

__all__ = [
    "BUFFER_DEG",
    "REGION_LAT",
    "REGION_LON",
    "VERSION_300M",
    "VERSION_4KM",
    "a_dataframe",
    "ingest_my_300m",
    "ingest_my_4km",
    "ingest_nrt_4km",
    "partition_path",
    "recortar_region",
    "recortar_sitio",
    "write_parquet",
]

#: Recorte regional del PLAN: 40–56°S / 66–78°O (en orden ascendente).
REGION_LAT = (-56.0, -40.0)
REGION_LON = (-78.0, -66.0)

#: Buffer alrededor de un centro para el 300 m (~5,5 km en latitud).
BUFFER_DEG = 0.05

VERSION_4KM = "202611"
VERSION_NRT_4KM = "202311"
VERSION_300M = "202211"

_COLUMNAS = [
    "time",
    "latitude",
    "longitude",
    "chl",
    "chl_uncertainty",
    "flags",
    "dataset_id",
    "version",
    "downloaded_at",
]


def recortar_region(
    ds,
    *,
    lat_min: float = REGION_LAT[0],
    lat_max: float = REGION_LAT[1],
    lon_min: float = REGION_LON[0],
    lon_max: float = REGION_LON[1],
):
    """Recorta un ``xarray.Dataset`` a la caja regional (lat/lon ascendentes)."""
    return ds.sel(
        latitude=slice(lat_min, lat_max),
        longitude=slice(lon_min, lon_max),
    )


def recortar_sitio(ds, lat: float, lon: float, *, buffer_deg: float = BUFFER_DEG):
    """Recorta un ``xarray.Dataset`` a un buffer cuadrado alrededor de un centro."""
    return ds.sel(
        latitude=slice(lat - buffer_deg, lat + buffer_deg),
        longitude=slice(lon - buffer_deg, lon + buffer_deg),
    )


def a_dataframe(
    ds_slice,
    *,
    dataset_id: str,
    version: str,
    downloaded_at: str,
    centro: str | None = None,
) -> pd.DataFrame:
    """Convierte un recorte con un solo tiempo a la tabla larga estable."""
    df = ds_slice.to_dataframe().reset_index()
    renombrar = {"CHL": "chl", "CHL_uncertainty": "chl_uncertainty"}
    df = df.rename(columns={k: v for k, v in renombrar.items() if k in df.columns})
    df["time"] = pd.to_datetime(df["time"])
    df["dataset_id"] = dataset_id
    df["version"] = version
    df["downloaded_at"] = downloaded_at
    if centro is not None:
        df["centro"] = str(centro)
    columnas = _COLUMNAS + (["centro"] if centro is not None else [])
    return df[columnas]


def partition_path(
    base: str | Path,
    year: int,
    month: int,
    *,
    day: int | None = None,
    centro: str | None = None,
) -> Path:
    """Ruta de una partición Parquet.

    ``4 km``: ``base/year=YYYY/month=MM/day=DD/part-0.parquet``.
    ``300 m``: ``base/year=YYYY/month=MM/centro=<codigo>/part-0.parquet``.
    """
    raiz = Path(base) / f"year={year:04d}" / f"month={month:02d}"
    if centro is not None:
        return raiz / f"centro={centro}" / "part-0.parquet"
    if day is None:
        raise ValueError("para 4 km hay que indicar day")
    return raiz / f"day={day:02d}" / "part-0.parquet"


def write_parquet(df: pd.DataFrame, path: str | Path) -> Path:
    """Escribe una partición Parquet, creando los directorios."""
    destino = Path(path)
    destino.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(destino, index=False)
    return destino


def _dias(start: date, end: date) -> Iterable[date]:
    dia = start
    while dia <= end:
        yield dia
        dia += timedelta(days=1)


def _ingest_4km(
    start: date,
    end: date,
    out_dir: str | Path,
    *,
    product_id: str,
    dataset_id: str,
    version: str,
) -> list[Path]:
    """Implementación común de la ingesta diaria 4 km (MY o NRT)."""
    ds = open_asset(product_id=product_id, dataset_id=dataset_id)
    ahora = datetime.now(UTC).isoformat()
    escritos: list[Path] = []
    try:
        recorte = recortar_region(ds)
        for dia in _dias(start, end):
            destino = partition_path(out_dir, dia.year, dia.month, day=dia.day)
            if destino.exists():
                continue
            ventana = recorte.sel(time=pd.Timestamp(dia))
            df = a_dataframe(
                ventana,
                dataset_id=dataset_id,
                version=version,
                downloaded_at=ahora,
            )
            write_parquet(df, destino)
            escritos.append(destino)
    finally:
        ds.close()
    return escritos


def ingest_my_4km(
    start: date,
    end: date,
    out_dir: str | Path = "data/processed/chl_4km",
) -> list[Path]:
    """Ingesta MY 4 km diario para ``start``..``end`` (inclusive).

    Cada día se selecciona y escribe por separado para no cargar un mes entero
    en memoria. Si una partición ya existe, se omite (idempotente).
    """
    return _ingest_4km(
        start,
        end,
        out_dir,
        product_id=PRODUCT_ID,
        dataset_id=f"{DATASET_MY_DIARIO}_{VERSION_4KM}",
        version=VERSION_4KM,
    )


def ingest_nrt_4km(
    start: date,
    end: date,
    out_dir: str | Path = "data/processed/chl_nrt_4km",
) -> list[Path]:
    """Ingesta NRT 4 km diario (mismo recorte y esquema que el MY)."""
    return _ingest_4km(
        start,
        end,
        out_dir,
        product_id=PRODUCT_ID_NRT,
        dataset_id=f"{DATASET_NRT_DIARIO}_{VERSION_NRT_4KM}",
        version=VERSION_NRT_4KM,
    )


def ingest_my_300m(
    sitios: Iterable[object],
    months: Iterable[str],
    out_dir: str | Path = "data/processed/chl_300m",
) -> list[Path]:
    """Ingesta MY 300 m mensual en buffers de los sitios C4.

    ``sitios`` es una lista de objetos con ``centro``, ``lat`` y ``lon`` (los
    :class:`fan_risk.ingest.sitios.Sitio` del catálogo). ``months`` usa
    ``YYYY-MM``.
    """
    ds = open_asset(version=VERSION_300M)
    dataset_id = f"cmems_obs-oc_glo_bgc-plankton_my_l4-olci-300m_P1M_{VERSION_300M}"
    ahora = datetime.now(UTC).isoformat()
    escritos: list[Path] = []
    try:
        for mes in months:
            anio, mes_num = (int(x) for x in mes.split("-"))
            for sitio in sitios:
                destino = partition_path(out_dir, anio, mes_num, centro=str(sitio.centro))
                if destino.exists():
                    continue
                ventana = recortar_sitio(ds, sitio.lat, sitio.lon).sel(
                    time=pd.Timestamp(f"{mes}-01")
                )
                df = a_dataframe(
                    ventana,
                    dataset_id=dataset_id,
                    version=VERSION_300M,
                    downloaded_at=ahora,
                    centro=str(sitio.centro),
                )
                write_parquet(df, destino)
                escritos.append(destino)
    finally:
        ds.close()
    return escritos
