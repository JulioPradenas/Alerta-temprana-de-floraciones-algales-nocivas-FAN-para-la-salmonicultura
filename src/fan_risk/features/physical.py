"""Extracción de física GLORYS/PHY en sitios C4 (S3, E3.2).

GLORYS/PHY tienen ~0,083° (~9 km) y los centros C4 están en fiordos; en varios
casos el píxel del centro es tierra o el buffer ±0,05° queda vacío. Por eso se
usa el píxel oceánico válido más cercano dentro de un radio máximo y se guarda
la distancia para que el desajuste espacial sea auditable. No se imputa: si no
hay píxel válido dentro del radio, el sitio queda sin física para esa fecha.

Además de la superficie (0,5 m), GLORYS/PHY permiten pedir el nivel más cercano
a 20 m (21,59882 m). Con ambas capas se calcula la estratificación como
``stratification_dt = sst - thetao_20m`` (ΔT 0–20 m) y
``stratification_drho`` (Δdensidad potencial 0–20 m con la ecuación de estado
EOS-80 de UNESCO 1983, P=0).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from fan_risk.features.climatology import (
    DAY_WINDOW,
    MIN_OBS_DOY,
    add_doy_z,
    climatology_doy,
)

__all__ = [
    "DEPTH_20M",
    "MAX_DISTANCE_DEG",
    "add_stratification_z",
    "eos80_density",
    "nearest_valid_pixel",
    "physical_profile_site_day",
    "physical_site_day_from_frame",
]

#: Radio máximo para aceptar un píxel oceánico vecino. COSTA/GLORYS no resuelve
#: muchos fiordos; 0,5° ~ 55 km en esta latitud y se reporta como distancia.
MAX_DISTANCE_DEG = 0.5

#: Nivel GLORYS/PHY más cercano a 20 m (verificado en el dataset, 2026-12-16).
DEPTH_20M = 21.59882

_VARIABLES = {
    "thetao": "sst",
    "so": "sal",
    "mlotst": "mld",
    "uo": "uo",
    "vo": "vo",
}

_SALINITY_TERM = (
    8.24493e-1,
    -4.0899e-3,
    7.6438e-5,
    -8.2467e-7,
    5.3875e-9,
)
_VOLUME_TERM = (-5.72466e-3, 1.0227e-4, -1.6546e-6)
_PURE_WATER = (
    999.842594,
    6.793952e-2,
    -9.095290e-3,
    1.001685e-4,
    -1.120083e-6,
    6.536332e-9,
)


def eos80_density(temperature: np.ndarray | float, salinity: np.ndarray | float) -> np.ndarray:
    """Densidad potencial (P=0) en kg/m³ según EOS-80 (UNESCO 1983).

    Acepta escalares o arrays de temperatura (°C) y salinidad (PSU). Con
    ``NaN`` devuelve ``NaN``. No aplica el término de presión (P=0, densidad
    potencial), que es lo correcto para comparar capas superficiales.
    """
    t = np.asarray(temperature, dtype="float64")
    s = np.asarray(salinity, dtype="float64")
    rho_w = np.zeros_like(t, dtype="float64")
    for i, coef in enumerate(_PURE_WATER):
        rho_w = rho_w + coef * t**i
    a = np.zeros_like(t, dtype="float64")
    for i, coef in enumerate(_SALINITY_TERM):
        a = a + coef * t**i
    b = np.zeros_like(t, dtype="float64")
    for i, coef in enumerate(_VOLUME_TERM):
        b = b + coef * t**i
    rho = rho_w + a * s + b * s**1.5 + 4.8314e-4 * s**2
    return rho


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


def _extraer_pixel(
    frame: pd.DataFrame,
    sites: pd.DataFrame,
    *,
    columnas: tuple[str, ...],
    max_distance_deg: float,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Extrae un píxel fijo por sitio para las columnas pedidas.

    Devuelve ``(tabla_sitio_dia, distancias)``. ``distancias`` trae
    ``site_key``, ``distance_deg`` y ``encontrado`` para reutilizar el mismo
    píxel al cruzar capas (superficie y 20 m).
    """
    if missing_sites := {"site_key", "lat", "lon"} - set(sites.columns):
        raise ValueError(f"faltan columnas en sitios: {sorted(missing_sites)}")
    data = frame.copy()
    data["time"] = pd.to_datetime(data["time"])
    times = pd.Index(sorted(data["time"].unique()))
    first = data[data["time"] == times[0]]
    filas: list[dict] = []
    distancias: list[dict] = []
    for site in sites.itertuples(index=False):
        target_lat, target_lon, distance = nearest_valid_pixel(
            first["latitude"].to_numpy(),
            first["longitude"].to_numpy(),
            first["thetao"].to_numpy(),
            lat=float(site.lat),
            lon=float(site.lon),
            max_distance_deg=max_distance_deg,
        )
        distancias.append(
            {
                "site_key": str(site.site_key),
                "distance_deg": distance,
                "encontrado": bool(np.isfinite(target_lat)),
                "target_lat": target_lat,
                "target_lon": target_lon,
            }
        )
        if np.isnan(target_lat):
            for fecha in times:
                fila = {"site_key": str(site.site_key), "date": pd.Timestamp(fecha)}
                fila.update({c: np.nan for c in columnas})
                filas.append(fila)
            continue
        sub = data[
            (data["latitude"] == target_lat) & (data["longitude"] == target_lon)
        ].sort_values("time")
        for row in sub.itertuples(index=False):
            fila = {"site_key": str(site.site_key), "date": pd.Timestamp(row.time)}
            fila.update({c: float(getattr(row, c)) for c in columnas})
            filas.append(fila)
    return pd.DataFrame(filas), pd.DataFrame(distancias)


def physical_profile_site_day(
    surface: pd.DataFrame,
    at_20m: pd.DataFrame,
    sites: pd.DataFrame,
    *,
    max_distance_deg: float = MAX_DISTANCE_DEG,
) -> pd.DataFrame:
    """Serie sitio-día con superficie y 20 m, más estratificación.

    ``surface`` es el Parquet mensual de 0,5 m y ``at_20m`` el de ~21,6 m
    (ambos con ``time, latitude, longitude, thetao, so, uo, vo, mlotst``). El
    píxel se elige de forma independiente en cada capa con el mismo criterio
    (válido más cercano); se cruza por ``site_key`` y ``date``.

    Columnas añadidas a la extracción de superficie:

    - ``thetao_20m``, ``so_20m``: temperatura y salinidad a ~21,6 m.
    - ``stratification_dt``: ``sst - thetao_20m`` (ΔT 0–20 m, °C).
    - ``stratification_drho``: ``rho(20 m) - rho(0,5 m)`` con EOS-80 (kg/m³),
      positivo cuando la columna es más densa abajo (estable).
    - ``stratification_available``: hay ambas capas finitas en la fecha.

    No se imputa: si falta una capa, las columnas de estratificación quedan
    ``NaN`` y ``stratification_available=False``.
    """
    sup, dist_sup = _extraer_pixel(
        surface,
        sites,
        columnas=("thetao", "so", "uo", "vo", "mlotst"),
        max_distance_deg=max_distance_deg,
    )
    if sup.empty:
        return sup
    sup = sup.rename(columns={"thetao": "sst", "so": "sal", "mlotst": "mld"})
    sup["current_speed"] = np.hypot(sup["uo"], sup["vo"])
    sup["physics_distance_deg"] = sup["site_key"].map(
        dict(zip(dist_sup["site_key"], dist_sup["distance_deg"], strict=True))
    )
    sup["available"] = np.isfinite(sup["sst"])

    prof, dist_prof = _extraer_pixel(
        at_20m,
        sites,
        columnas=("thetao", "so"),
        max_distance_deg=max_distance_deg,
    )
    prof = prof.rename(columns={"thetao": "thetao_20m", "so": "so_20m"})
    out = sup.merge(prof, on=["site_key", "date"], how="left", validate="1:1")
    out["physics_distance_20m_deg"] = out["site_key"].map(
        dict(zip(dist_prof["site_key"], dist_prof["distance_deg"], strict=True))
    )
    out["thetao_20m"] = out["thetao_20m"].astype("float64")
    out["so_20m"] = out["so_20m"].astype("float64")
    out["stratification_dt"] = out["sst"] - out["thetao_20m"]
    rho_0 = eos80_density(out["sst"].to_numpy(), out["sal"].to_numpy())
    rho_20 = eos80_density(out["thetao_20m"].to_numpy(), out["so_20m"].to_numpy())
    out["stratification_drho"] = rho_20 - rho_0
    out["stratification_available"] = np.isfinite(out["stratification_dt"]) & np.isfinite(
        out["so_20m"]
    )
    return out.sort_values(["site_key", "date"], kind="stable").reset_index(drop=True)


def add_stratification_z(
    daily: pd.DataFrame,
    *,
    value_col: str = "stratification_drho",
    z_col: str = "stratification_z",
    window: int = DAY_WINDOW,
    min_obs: int = MIN_OBS_DOY,
) -> pd.DataFrame:
    """Añade ``stratification_z`` (z diario de la estratificación).

    Usa el mismo estimador robusto que CHL y ERA5 (mediana/MAD por día del
    año en ±``window`` días, leave-one-year-out) sobre ``stratification_drho``
    (Δdensidad EOS-80 0–20 m, kg/m³), sin transformación logarítmica. No
    imputa: si falta ``stratification_drho`` o la línea base, el z es ``NaN``.
    """
    if value_col not in daily:
        raise ValueError(f"falta la columna {value_col}")
    clim = climatology_doy(
        daily,
        date_col="date",
        value_col=value_col,
        window=window,
        min_obs=min_obs,
    )
    out = add_doy_z(
        daily,
        clim,
        value_col=value_col,
        z_col=z_col,
        date_col="date",
    )
    return out
