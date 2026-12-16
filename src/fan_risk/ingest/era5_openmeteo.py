"""Respaldo de ERA5 diaria vía Open-Meteo (S3, E3.2).

La cola del CDS puede tardar horas por petición, lo que hace inviable el
backfill 2016–2026 en un plazo razonable. Open-Meteo publica el reanálisis
ERA5 en su API de archivo histórico (``models=era5``); este módulo convierte
sus series horarias al mismo contrato mensual que produce
``scripts/ingest_era5.py``: ``time`` (día UTC), ``latitude``, ``longitude``,
``u10``/``v10`` (media diaria), ``t2m`` (K), ``ssrd`` (J/m²/día) y ``tp`` (m).

La equivalencia se validó contra el piloto oficial de CDS 2021-04 en los 21
sitios: viento corr 0,999997 (diferencia máxima 0,020 m/s), radiación y lluvia
casi idénticas. T2m puede diferir hasta ~3,6 K por el ajuste de elevación de
Open-Meteo; se conserva solo como contexto y no entra en el índice. No se
imputa: un día con menos de 24 horas válidas queda ``NaN``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = [
    "ERA5_ASSET",
    "ERA5_VERSION",
    "HORAS_DIA",
    "REQUIRED_HOURLY",
    "daily_from_hourly",
    "era5_grid",
]

ERA5_ASSET = "ERA5"
ERA5_VERSION = "open-meteo-era5"
HORAS_DIA = 24
#: Columnas horarias que devuelve/computa la fuente.
REQUIRED_HOURLY = (
    "time",
    "temperature_2m",
    "wind_speed_10m",
    "wind_direction_10m",
    "shortwave_radiation",
    "precipitation",
)


def era5_grid() -> tuple[np.ndarray, np.ndarray]:
    """Rejilla ERA5 de 0,25° del recorte usado por el resto del pipeline."""
    lats = np.round(np.arange(-56.0, -40.0 + 1e-9, 0.25), 2)
    lons = np.round(np.arange(-78.0, -66.0 + 1e-9, 0.25), 2)
    return lats, lons


def _u_v(speed: pd.Series, direction_deg: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Componentes u/v a partir de rapidez y dirección meteorológica (desde dónde)."""
    rad = np.deg2rad(direction_deg.astype("float64"))
    speed = speed.astype("float64")
    return -speed * np.sin(rad), -speed * np.cos(rad)


def daily_from_hourly(hourly: pd.DataFrame) -> pd.DataFrame:
    """Agrega una serie horaria de Open-Meteo a días UTC completos.

    Devuelve ``time, u10, v10, t2m, ssrd, tp``. Un día con alguna de las cinco
    variables horarias incompleta queda en ``NaN`` (no se imputa ni se
    rellena con horas vecinas).
    """
    missing = set(REQUIRED_HOURLY) - set(hourly.columns)
    if missing:
        raise ValueError(f"faltan columnas horarias: {sorted(missing)}")
    data = hourly[list(REQUIRED_HOURLY)].copy()
    data["time"] = pd.to_datetime(data["time"], utc=True).dt.tz_localize(None)
    if data.empty:
        return pd.DataFrame(columns=["time", "u10", "v10", "t2m", "ssrd", "tp"])
    data["date"] = data["time"].dt.normalize()
    data["_u"], data["_v"] = _u_v(data["wind_speed_10m"], data["wind_direction_10m"])
    data["_ok"] = data[list(REQUIRED_HOURLY[1:])].notna().all(axis=1)
    grouped = data.groupby("date", sort=True)
    validos = grouped["_ok"].sum()
    indice = pd.date_range(data["date"].min(), data["date"].max(), freq="D")
    validos = validos.reindex(indice, fill_value=0)
    out = pd.DataFrame(
        {
            "time": indice,
            "u10": grouped["_u"].mean().reindex(indice),
            "v10": grouped["_v"].mean().reindex(indice),
            "t2m": grouped["temperature_2m"].mean().reindex(indice) + 273.15,
            "ssrd": grouped["shortwave_radiation"].sum(min_count=HORAS_DIA).reindex(indice)
            * 3600.0,
            "tp": grouped["precipitation"].sum(min_count=HORAS_DIA).reindex(indice) / 1000.0,
        }
    )
    incompleto = (validos != HORAS_DIA).to_numpy()
    for col in ("u10", "v10", "t2m", "ssrd", "tp"):
        out.loc[incompleto, col] = np.nan
    return out.reset_index(drop=True)
