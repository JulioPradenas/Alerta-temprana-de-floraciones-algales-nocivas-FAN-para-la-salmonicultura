#!/usr/bin/env python
"""Backfill ERA5 vía Open-Meteo (respaldo de la cola CDS) (S3, E3.2).

Descarga el reanálisis ERA5 horario de los centros C4 desde la API de archivo
histórico de Open-Meteo (``models=era5``) y escribe Parquet mensuales con el
mismo esquema que ``scripts/ingest_era5.py`` (``u10``/``v10`` medios diarios,
``t2m``, ``ssrd`` en J/m²/día y ``tp`` en m). Solo se guardan las celdas ERA5
0,25° más cercanas a los 21 centros C4, por lo que estos meses **no contienen
la rejilla regional completa** que sí trae el producto del CDS.

El respaldo se validó contra el piloto oficial CDS 2021-04 en los 21 sitios
(viento corr 0,999997; radiación y lluvia casi idénticas; T2m difiere hasta
~3,6 K por ajuste de elevación y es solo contexto). Los Parquet ya
existentes se conservan por defecto (p. ej. el piloto oficial); usar
``--force`` para reemplazarlos. Cada fila lleva ``version=open-meteo-era5``.

Uso::

    PYTHONPATH=src .venv/bin/python scripts/ingest_era5_openmeteo.py
    PYTHONPATH=src .venv/bin/python scripts/ingest_era5_openmeteo.py --start 2016 --end 2026-10-31
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd

from fan_risk.features.era5 import MAX_DISTANCE_DEG, nearest_grid_point
from fan_risk.features.site_series import site_metadata
from fan_risk.ingest.era5_openmeteo import (
    ERA5_ASSET,
    ERA5_VERSION,
    daily_from_hourly,
    era5_grid,
)

API = "https://archive-api.open-meteo.com/v1/archive"
HOURLY = "temperature_2m,wind_speed_10m,wind_direction_10m,shortwave_radiation,precipitation"
COLUMNAS = [
    "time",
    "latitude",
    "longitude",
    "u10",
    "v10",
    "t2m",
    "ssrd",
    "tp",
    "asset",
    "version",
    "downloaded_at",
]


def _celdas(sites: pd.DataFrame) -> pd.DataFrame:
    """Celda ERA5 0,25° más cercana para cada centro C4."""
    lats, lons = era5_grid()
    malla_lat, malla_lon = np.meshgrid(lats, lons, indexing="ij")
    grid_lat = malla_lat.ravel()
    grid_lon = malla_lon.ravel()
    filas = []
    for site in sites.itertuples(index=False):
        tlat, tlon, dist = nearest_grid_point(
            grid_lat, grid_lon, lat=float(site.lat), lon=float(site.lon)
        )
        filas.append(
            {
                "site_key": str(site.site_key),
                "lat": float(site.lat),
                "lon": float(site.lon),
                "target_lat": tlat,
                "target_lon": tlon,
                "distance_deg": dist,
                "dentro_de_radio": bool(np.isfinite(dist) and dist <= MAX_DISTANCE_DEG),
            }
        )
    return pd.DataFrame(filas)


def _pedir(anio: int, ini: str, fin: str, celdas: pd.DataFrame) -> object:
    params = {
        "latitude": ",".join(f"{v:.2f}" for v in celdas["target_lat"]),
        "longitude": ",".join(f"{v:.2f}" for v in celdas["target_lon"]),
        "start_date": ini,
        "end_date": fin,
        "hourly": HOURLY,
        "models": "era5",
        "timezone": "UTC",
        "wind_speed_unit": "ms",
        "cell_selection": "nearest",
        "format": "json",
    }
    url = f"{API}?{urlencode(params)}"
    for intento in range(1, 4):
        req = Request(url, headers={"User-Agent": "fan-risk/0.1 (ERA5 backfill)"})
        try:
            with urlopen(req, timeout=240) as resp:
                return json.load(resp)
        except HTTPError as exc:
            detalle = exc.read()[:300] if hasattr(exc, "read") else b""
            if exc.code in (429, 500, 502, 503, 504) and intento < 3:
                print(f"Open-Meteo HTTP {exc.code}; reintento {intento}…", flush=True)
                time.sleep(20 * intento)
                continue
            raise RuntimeError(f"Open-Meteo HTTP {exc.code}: {detalle!r}") from exc
        except (URLError, TimeoutError) as exc:
            if intento < 3:
                print(f"Open-Meteo {type(exc).__name__}; reintento {intento}…", flush=True)
                time.sleep(20 * intento)
                continue
            raise
    raise RuntimeError("no se pudo descargar de Open-Meteo")


def _asignar(payload: object, celdas: pd.DataFrame) -> dict[int, dict]:
    """Asocia cada respuesta con su celda pedida (por coordenada más cercana)."""
    respuestas = payload if isinstance(payload, list) else [payload]
    coords = celdas[["target_lat", "target_lon"]].to_numpy(dtype="float64")
    asignados: dict[int, dict] = {}
    for respuesta in respuestas:
        if not isinstance(respuesta, dict) or "hourly" not in respuesta:
            raise RuntimeError(f"respuesta Open-Meteo inesperada: {str(respuesta)[:300]}")
        lat = float(respuesta["latitude"])
        lon = float(respuesta["longitude"])
        dlat = coords[:, 0] - lat
        dlon = (coords[:, 1] - lon) * np.cos(np.deg2rad(lat))
        dist = np.hypot(dlat, dlon)
        indice = int(np.argmin(dist))
        if dist[indice] > 0.2:
            raise RuntimeError(f"respuesta a {lat},{lon} fuera de las celdas pedidas")
        if indice in asignados:
            continue
        asignados[indice] = respuesta
    if len(asignados) != len(celdas):
        raise RuntimeError(f"Open-Meteo devolvió {len(asignados)} celdas de {len(celdas)} pedidas")
    return asignados


def _diario(celdas: pd.DataFrame, respuestas: dict[int, dict], rango: pd.DatetimeIndex):
    partes = []
    for indice, respuesta in sorted(respuestas.items()):
        celda = celdas.iloc[indice]
        diario = daily_from_hourly(pd.DataFrame(respuesta["hourly"]))
        diario = diario.set_index("time").reindex(rango).rename_axis("time").reset_index()
        diario["latitude"] = float(celda["target_lat"])
        diario["longitude"] = float(celda["target_lon"])
        partes.append(diario)
    return pd.concat(partes, ignore_index=True)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sites", default="reports/spike/C4_sites.csv")
    parser.add_argument("--out-dir", default="data/processed/era5")
    parser.add_argument("--start", default="2016-01-01", help="fecha inicial (YYYY-MM-DD o YYYY)")
    parser.add_argument("--end", default="2026-10-31", help="fecha final (YYYY-MM-DD o YYYY-MM-DD)")
    parser.add_argument(
        "--force",
        action="store_true",
        help="reecribe meses existentes (por defecto conserva el piloto CDS y otros ya bajados)",
    )
    args = parser.parse_args(argv[1:])

    sites = site_metadata(pd.read_csv(args.sites))
    celdas_sitios = _celdas(sites)
    if (~celdas_sitios["dentro_de_radio"]).any():
        print("AVISO: celdas fuera de 0,5° para:")
        print(celdas_sitios.loc[~celdas_sitios["dentro_de_radio"]].to_string(index=False))
    celdas = (
        celdas_sitios[["target_lat", "target_lon", "distance_deg", "dentro_de_radio"]]
        .drop_duplicates(["target_lat", "target_lon"])
        .reset_index(drop=True)
    )
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    celdas_sitios.to_csv(out_dir.parent / "era5_openmeteo_cells.csv", index=False)

    inicio = pd.Timestamp(args.start)
    fin = pd.Timestamp(args.end)
    if len(str(args.end).strip()) == 4:
        fin = pd.Timestamp(f"{args.end}-12-31")
    ahora = datetime.now(UTC).isoformat()
    total = 0
    for anio in range(inicio.year, fin.year + 1):
        ini_anio = max(inicio, pd.Timestamp(f"{anio}-01-01"))
        fin_anio = min(fin, pd.Timestamp(f"{anio}-12-31"))
        meses = list(range(ini_anio.month, fin_anio.month + 1))
        pendientes = [
            mes
            for mes in meses
            if args.force
            or not (out_dir / f"year={anio:04d}" / f"month={mes:02d}" / "part-0.parquet").exists()
        ]
        if not pendientes:
            print(f"{anio}: todos los meses existen", flush=True)
            continue
        rango = pd.date_range(ini_anio, fin_anio, freq="D")
        payload = _pedir(anio, ini_anio.strftime("%Y-%m-%d"), fin_anio.strftime("%Y-%m-%d"), celdas)
        respuestas = _asignar(payload, celdas)
        diario = _diario(celdas, respuestas, rango)
        for mes in pendientes:
            d = diario[(diario["time"].dt.year == anio) & (diario["time"].dt.month == mes)].copy()
            d["asset"] = ERA5_ASSET
            d["version"] = ERA5_VERSION
            d["downloaded_at"] = ahora
            d = d[COLUMNAS].sort_values(["time", "latitude", "longitude"], kind="stable")
            destino = out_dir / f"year={anio:04d}" / f"month={mes:02d}" / "part-0.parquet"
            destino.parent.mkdir(parents=True, exist_ok=True)
            d.to_parquet(destino, index=False)
            total += len(d)
            print(
                f"{anio:04d}-{mes:02d}: {len(d)} filas, "
                f"{int(d['u10'].isna().sum())} celdas-día con u10 NaN -> {destino}",
                flush=True,
            )
    print(f"Open-Meteo ERA5: {total} filas escritas", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
