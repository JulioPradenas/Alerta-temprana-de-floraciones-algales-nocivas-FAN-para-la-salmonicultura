"""Extracción ERA5 diaria por sitio y features atmosféricas (S3, E3.2).

Lee los Parquet mensuales de ERA5 (``derived-era5-single-levels-daily-
statistics``, 0,25°) y toma la celda más cercana a cada centro C4, reportando
la distancia. No imputa: si no hay celda dentro del radio, la serie del sitio
queda ``NaN``.

Variables derivadas (``PLAN.md`` §7.2):

- ``wind``: intensidad del viento a 10 m en m/s, ``hypot(u10, v10)``.
  No se calculan rachas: ERA5 aquí es media diaria, no máxima.
- ``ssrd``: radiación solar superficial diaria; se convierte de J/m²/día a
  W/m² dividiendo por 86 400 y en la tabla semanal se promedia por día.
- ``tp7d``: precipitación total acumulada en 7 días (m), suma móvil diaria
  con ``min_periods=7``; en la tabla semanal es la suma de los 7 días de la
  semana (lunes–domingo), equivalente a la acumulación 7 d al domingo.
- ``t2m``: temperatura a 2 m (K), contexto.

Las anomalías se calculan con :func:`fan_risk.features.climatology.
climatology_doy` (mediana y MAD en ventana ±15 d, leave-one-year-out) y
:func:`add_doy_z`, el mismo estimador robusto que CHL pero sin log.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from fan_risk.features.climatology import (
    DAY_WINDOW,
    MIN_OBS_DOY,
    Z_FLOOR,
    add_doy_z,
    climatology_doy,
)

__all__ = [
    "ERA5_COLUMNS",
    "ERA5_SECONDS_DAY",
    "add_era5_anomalies",
    "add_precip_accumulation",
    "era5_site_day_from_frame",
    "era5_weekly_features",
    "nearest_grid_point",
]

ERA5_COLUMNS = ("time", "latitude", "longitude", "u10", "v10", "t2m", "ssrd", "tp")
ERA5_SECONDS_DAY = 86400.0
#: Radio máximo (grados) para aceptar la celda ERA5 más cercana.
MAX_DISTANCE_DEG = 0.5


def nearest_grid_point(
    latitude: np.ndarray,
    longitude: np.ndarray,
    *,
    lat: float,
    lon: float,
) -> tuple[float, float, float]:
    """Celda de rejilla más cercana en distancia local (corrige longitud por cos lat).

    No filtra por radio; el consumidor decide si la distancia es aceptable.
    """
    lat_arr = np.asarray(latitude, dtype="float64")
    lon_arr = np.asarray(longitude, dtype="float64")
    if lat_arr.size == 0 or not np.isfinite(lat_arr).any():
        return (np.nan, np.nan, np.nan)
    dlat = lat_arr - float(lat)
    dlon = (lon_arr - float(lon)) * np.cos(np.deg2rad(float(lat)))
    dist = np.hypot(dlat, dlon)
    idx = int(np.nanargmin(dist))
    return (float(lat_arr[idx]), float(lon_arr[idx]), float(dist[idx]))


def era5_site_day_from_frame(
    frame: pd.DataFrame,
    sites: pd.DataFrame,
    *,
    max_distance_deg: float = MAX_DISTANCE_DEG,
) -> pd.DataFrame:
    """Extrae ERA5 diaria por sitio desde uno o varios meses apilados.

    ``sites`` debe traer ``site_key``, ``lat`` y ``lon``. Devuelve una fila por
    sitio y fecha con ``wind``, ``ssrd`` (J/m²/día), ``tp`` (m), ``t2m`` (K),
    ``era5_distance_deg`` y ``available``. Si la celda más cercana supera el
    radio, las variables quedan ``NaN`` y ``available=False``.
    """
    missing = set(ERA5_COLUMNS) - set(frame.columns)
    if missing:
        raise ValueError(f"faltan columnas ERA5: {sorted(missing)}")
    if missing_sites := {"site_key", "lat", "lon"} - set(sites.columns):
        raise ValueError(f"faltan columnas en sitios: {sorted(missing_sites)}")
    data = frame[list(ERA5_COLUMNS)].copy()
    data["time"] = pd.to_datetime(data["time"])
    data = data.sort_values("time", kind="stable")
    grid = data[["latitude", "longitude"]].drop_duplicates().to_numpy(dtype="float64")
    times = pd.Index(data["time"].dropna().unique())
    out: list[pd.DataFrame] = []
    for site in sites.itertuples(index=False):
        target_lat, target_lon, distance = nearest_grid_point(
            grid[:, 0], grid[:, 1], lat=float(site.lat), lon=float(site.lon)
        )
        if not np.isfinite(target_lat) or distance > max_distance_deg:
            filas = pd.DataFrame({"site_key": str(site.site_key), "date": times})
            filas["wind"] = np.nan
            filas["ssrd"] = np.nan
            filas["tp"] = np.nan
            filas["t2m"] = np.nan
            filas["available"] = False
            filas["era5_distance_deg"] = distance
            out.append(filas)
            continue
        sub = data[(data["latitude"] == target_lat) & (data["longitude"] == target_lon)].copy()
        sub["site_key"] = str(site.site_key)
        sub = sub.rename(columns={"time": "date"})
        sub["wind"] = np.hypot(sub["u10"], sub["v10"])
        sub["available"] = (
            np.isfinite(sub["u10"])
            & np.isfinite(sub["v10"])
            & np.isfinite(sub["t2m"])
            & np.isfinite(sub["ssrd"])
            & np.isfinite(sub["tp"])
        )
        sub["era5_distance_deg"] = distance
        out.append(
            sub[["site_key", "date", "wind", "ssrd", "tp", "t2m", "available", "era5_distance_deg"]]
        )
    result = pd.concat(out, ignore_index=True)
    return result.sort_values(["site_key", "date"], kind="stable").reset_index(drop=True)


def add_precip_accumulation(daily: pd.DataFrame, *, days: int = 7) -> pd.DataFrame:
    """Añade ``tp7d``: suma móvil de ``tp`` por sitio con ``min_periods=days``.

    Antes de la ventana móvil reindexa cada sitio a una serie diaria completa:
    así un mes que falta no se puentea sumando el día anterior y el posterior.
    """
    data = daily.sort_values(["site_key", "date"], kind="stable").copy()
    data["date"] = pd.to_datetime(data["date"])
    partes: list[pd.DataFrame] = []
    for _, grupo in data.groupby("site_key", sort=False):
        indice = pd.date_range(grupo["date"].min(), grupo["date"].max(), freq="D")
        completo = grupo.set_index("date").reindex(indice)
        completo["site_key"] = grupo["site_key"].iloc[0]
        completo["date"] = completo.index
        completo["tp7d"] = completo["tp"].rolling(window=days, min_periods=days).sum().to_numpy()
        partes.append(completo.reset_index(drop=True))
    out = pd.concat(partes, ignore_index=True)
    columnas = [c for c in data.columns if c != "tp7d"] + ["tp7d"]
    return out[columnas].sort_values(["site_key", "date"], kind="stable").reset_index(drop=True)


def add_era5_anomalies(
    daily: pd.DataFrame,
    *,
    window: int = DAY_WINDOW,
    min_obs: int = MIN_OBS_DOY,
    z_floor: float = Z_FLOOR,
) -> pd.DataFrame:
    """Añade ``wind_z``, ``ssrd_z`` y ``tp7d_z`` (mediana/MAD por día del año).

    Usa ``climatology_doy`` leave-one-year-out y ``add_doy_z``, el mismo
    estimador robusto que CHL. ``wind_z`` y ``ssrd_z`` se calculan sobre el
    valor diario; ``tp7d_z`` sobre la lluvia acumulada 7 días (requiere
    ``tp7d``, ver :func:`add_precip_accumulation`). No imputa.
    """
    data = daily.copy()
    for variable, zcol in (
        ("wind", "wind_z"),
        ("ssrd", "ssrd_z"),
        ("tp7d", "tp7d_z"),
    ):
        clim = climatology_doy(
            data,
            date_col="date",
            value_col=variable,
            window=window,
            min_obs=min_obs,
        )
        data = add_doy_z(
            data,
            clim,
            value_col=variable,
            z_col=zcol,
            date_col="date",
            z_floor=z_floor,
        )
    return data


def _mediana_no_finitos(values: np.ndarray) -> float:
    arr = np.asarray(values, dtype="float64")
    finite = arr[np.isfinite(arr)]
    return float(np.median(finite)) if finite.size else float("nan")


def era5_weekly_features(daily: pd.DataFrame) -> pd.DataFrame:
    """Resume ERA5 diaria por sitio × semana (lunes–domingo).

    Requiere columnas ``site_key, date, wind, ssrd, tp``. Semana completa
    (7 días) para ``tp7d``; si falta un día, la lluvia semanal queda ``NaN``
    (no se imputa). La radiación se convierte a W/m².
    """
    data = daily.copy()
    data["date"] = pd.to_datetime(data["date"])
    data["week_start"] = (
        data["date"] - pd.to_timedelta(data["date"].dt.day_of_week, unit="D")
    ).dt.normalize()
    aggregated = {
        "wind": ("wind", _mediana_no_finitos),
        "ssrd": ("ssrd", _mediana_no_finitos),
        "tp7d": ("tp", lambda s: float(s.sum(min_count=7)) if len(s) >= 7 else np.nan),
        "t2m": ("t2m", _mediana_no_finitos),
        "era5_available": ("available", "mean"),
        "era5_n_days": ("date", "nunique"),
    }
    for col in ("wind_z", "ssrd_z", "tp7d_z"):
        if col in data.columns:
            aggregated[col] = (col, _mediana_no_finitos)
    if "era5_distance_deg" in data.columns:
        aggregated["era5_distance_deg"] = ("era5_distance_deg", "mean")
    grouped = data.groupby(["site_key", "week_start"], sort=True)
    out = grouped.agg(**aggregated).reset_index()
    out["ssrd"] = out["ssrd"] / ERA5_SECONDS_DAY
    return out
