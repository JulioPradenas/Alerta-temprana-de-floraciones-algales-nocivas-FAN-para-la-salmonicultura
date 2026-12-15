"""Extracción de física GLORYS/PHY en sitios C4 (S3, E3.2).

GLORYS/PHY tienen ~0,083° (~9 km) y los centros C4 están en fiordos; en varios
casos el píxel del centro es tierra o el buffer ±0,05° queda vacío. Por eso se
usa el píxel oceánico válido más cercano dentro de un radio máximo y se guarda
la distancia para que el desajuste espacial sea auditable. No se imputa: si no
hay píxel válido dentro del radio, el sitio queda sin física para esa fecha.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = [
    "MAX_DISTANCE_DEG",
    "nearest_valid_pixel",
    "physical_site_day_from_frame",
]

#: Radio máximo para aceptar un píxel oceánico vecino. COSTA/GLORYS no resuelve
#: muchos fiordos; 0,5° ~ 55 km en esta latitud y se reporta como distancia.
MAX_DISTANCE_DEG = 0.5

_VARIABLES = {
    "thetao": "sst",
    "so": "sal",
    "mlotst": "mld",
    "uo": "uo",
    "vo": "vo",
}


def nearest_valid_pixel(
    latitude: np.ndarray,
    longitude: np.ndarray,
    values: np.ndarray,
    *,
    lat: float,
    lon: float,
    max_distance_deg: float = MAX_DISTANCE_DEG,
) -> tuple[float, float, float]:
    """Píxel válido más cercano al sitio y su distancia geodésica aproximada.

    Returns
    -------
    (target_lat, target_lon, distance_deg)
        Si no hay un píxel válido dentro de ``max_distance_deg``, los dos
        primeros valores son ``NaN`` y ``distance_deg`` es la distancia al
        válido más cercano (para diagnosticar por qué falta).
    """
    lat_arr = np.asarray(latitude, dtype="float64")
    lon_arr = np.asarray(longitude, dtype="float64")
    val = np.asarray(values, dtype="float64")
    if not (lat_arr.shape == lon_arr.shape == val.shape):
        raise ValueError("latitude, longitude y values deben tener la misma forma")
    valid = np.isfinite(val)
    if not valid.any():
        return (np.nan, np.nan, np.nan)
    # Aproximación local: 1° de longitud se acorta por cos(lat).
    scale = np.cos(np.deg2rad(lat))
    dist = np.sqrt((lat_arr - lat) ** 2 + ((lon_arr - lon) * scale) ** 2)
    dist_valid = dist[valid]
    idx = int(np.flatnonzero(valid)[int(np.argmin(dist_valid))])
    dist_min = float(dist[idx])
    if dist_min > max_distance_deg:
        return (np.nan, np.nan, dist_min)
    return (float(lat_arr[idx]), float(lon_arr[idx]), dist_min)


def physical_site_day_from_frame(
    frame: pd.DataFrame,
    sites: pd.DataFrame,
    *,
    max_distance_deg: float = MAX_DISTANCE_DEG,
) -> pd.DataFrame:
    """Convierte un mes de física regional en una tabla sitio-día.

    ``sites`` debe traer ``site_key``, ``lat`` y ``lon``. El píxel oceánico se
    elige con la primera fecha del archivo (``thetao`` finito) para tener una
    ubicación estable; las fechas posteriores usan ese mismo píxel. Si falta
    el píxel, se generan filas con ``NaN`` y ``available=False``.
    """
    required = {"time", "latitude", "longitude", "thetao", "so", "uo", "vo", "mlotst"}
    if missing := required - set(frame.columns):
        raise ValueError(f"faltan columnas físicas: {sorted(missing)}")
    if missing_sites := {"site_key", "lat", "lon"} - set(sites.columns):
        raise ValueError(f"faltan columnas en sitios: {sorted(missing_sites)}")

    data = frame.copy()
    data["time"] = pd.to_datetime(data["time"])
    times = pd.Index(sorted(data["time"].unique()))
    first_time = times[0]
    first = data[data["time"] == first_time]
    out: list[dict] = []
    for site in sites.itertuples(index=False):
        target_lat, target_lon, distance = nearest_valid_pixel(
            first["latitude"].to_numpy(),
            first["longitude"].to_numpy(),
            first["thetao"].to_numpy(),
            lat=float(site.lat),
            lon=float(site.lon),
            max_distance_deg=max_distance_deg,
        )
        if np.isnan(target_lat):
            for fecha in times:
                out.append(
                    {
                        "site_key": str(site.site_key),
                        "date": pd.Timestamp(fecha),
                        "sst": np.nan,
                        "sal": np.nan,
                        "mld": np.nan,
                        "uo": np.nan,
                        "vo": np.nan,
                        "current_speed": np.nan,
                        "physics_distance_deg": distance,
                        "available": False,
                    }
                )
            continue
        sub = data[
            (data["latitude"] == target_lat) & (data["longitude"] == target_lon)
        ].sort_values("time")
        for row in sub.itertuples(index=False):
            sst = float(row.thetao)
            uo = float(row.uo)
            vo = float(row.vo)
            out.append(
                {
                    "site_key": str(site.site_key),
                    "date": pd.Timestamp(row.time),
                    "sst": sst,
                    "sal": float(row.so),
                    "mld": float(row.mlotst),
                    "uo": uo,
                    "vo": vo,
                    "current_speed": float(np.hypot(uo, vo)),
                    "physics_distance_deg": distance,
                    "available": bool(np.isfinite(sst)),
                }
            )
    result = pd.DataFrame(out)
    if result.empty:
        return result
    return result.sort_values(["site_key", "date"], kind="stable").reset_index(drop=True)
