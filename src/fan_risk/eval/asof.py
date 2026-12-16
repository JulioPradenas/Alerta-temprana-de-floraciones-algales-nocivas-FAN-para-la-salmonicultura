"""Features semanales as-of para el backtest S4 (ADR-04).

Cada fila corresponde a una emisión del lunes ``week_start``. Los features
usan únicamente observaciones cuya fecha de disponibilidad (fecha válida +
latencia) es ≤ la fecha de emisión. La climatología se recalcula con
``only_prior_years=True``: para un valor de 2021 usa solo años anteriores, no
el propio año ni años futuros. No se imputan valores.

La ventana de features es de ``window_days`` días y termina en
``week_start - latency_days`` (el último día disponible a la emisión).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from fan_risk.features.climatology import (
    DAY_WINDOW,
    MIN_OBS_DAILY,
    MIN_OBS_DOY,
    Z_FLOOR,
    add_daily_anomaly,
    add_doy_z,
    climatology_doy,
)

__all__ = [
    "asof_chl_4km_weekly",
    "asof_era5_weekly",
    "asof_feature_table",
    "asof_physical_weekly",
    "weekly_issue_dates",
]


def weekly_issue_dates(
    start: str | pd.Timestamp, end: str | pd.Timestamp, weekday: int = 0
) -> pd.DatetimeIndex:
    """Lunes (u otro día) entre start y end, ambos inclusive."""
    inicio = pd.Timestamp(start).normalize()
    fin = pd.Timestamp(end).normalize()
    if inicio > fin:
        raise ValueError("start > end")
    offset = (weekday - inicio.day_of_week) % 7
    return pd.date_range(inicio + pd.Timedelta(days=offset), fin, freq="7D")


def _rolling_window(
    group: pd.DataFrame,
    *,
    window: int,
    base_columns: list[str],
) -> tuple[pd.DataFrame, pd.DatetimeIndex]:
    """Reindexa un sitio a días completos y prepara las series de la ventana."""
    g = group.set_index("date").sort_index()
    rango = pd.date_range(g.index.min(), g.index.max(), freq="D")
    g = g.reindex(rango)
    present = pd.Series(1.0, index=group["date"]).reindex(rango)
    en_ventana = present.rolling(window, min_periods=1).sum()
    data = {col: g[col] for col in base_columns if col in g}
    data["_present"] = en_ventana
    return pd.DataFrame(data), rango


def _seleccionar_emision(
    roll: pd.DataFrame, issues: pd.DatetimeIndex, *, latency_days: int, suffix: str
) -> pd.DataFrame:
    """Toma las fechas de corte ``issue - latency`` y etiqueta por emisión."""
    cutoff = issues - pd.Timedelta(days=latency_days)
    selected = roll.reindex(cutoff)
    selected.index.name = f"cutoff_{suffix}"
    selected = selected.reset_index()
    selected["week_start"] = selected[f"cutoff_{suffix}"] + pd.Timedelta(days=latency_days)
    return selected


def asof_chl_4km_weekly(
    daily: pd.DataFrame,
    issues: pd.DatetimeIndex,
    *,
    latency_days: int = 8,
    window_days: int = 7,
    min_obs: int = MIN_OBS_DAILY,
) -> pd.DataFrame:
    """Features semanales as-of de CHL 4 km con climatología de años previos."""
    issues = pd.DatetimeIndex(issues).normalize()
    cols = [
        "site_key",
        "date",
        "log_chl",
        "chl_median",
        "coverage_frac",
        "land_frac",
        "n_valid_pixels",
    ]
    data = daily[cols].copy()
    data["date"] = pd.to_datetime(data["date"]).dt.normalize()
    data = data.sort_values(["site_key", "date"], kind="stable")
    clim = climatology_doy(
        data,
        value_col="log_chl",
        window=DAY_WINDOW,
        min_obs=min_obs,
        only_prior_years=True,
    )
    data = add_daily_anomaly(data, clim)
    partes: list[pd.DataFrame] = []
    for site, group in data.groupby("site_key", sort=False):
        frame, _ = _rolling_window(group, window=window_days, base_columns=["z"])
        roll = pd.DataFrame(index=frame.index)
        roll["z_chl"] = frame["z"].rolling(window_days, min_periods=1).median()
        roll["z_p90"] = frame["z"].rolling(window_days, min_periods=1).quantile(0.9)
        roll["frac_z_gt2"] = (
            frame["z"]
            .rolling(window_days, min_periods=1)
            .apply(
                lambda a: float((a[np.isfinite(a)] > 2).mean()) if np.isfinite(a).any() else np.nan,
                raw=True,
            )
        )
        grouped = group.set_index("date").sort_index()
        full = grouped.reindex(roll.index)
        for col in ("chl_median", "coverage_frac", "land_frac"):
            roll[col] = full[col].rolling(window_days, min_periods=1).median()
        roll["n_valid_pixels"] = full["n_valid_pixels"].rolling(window_days, min_periods=1).sum()
        roll["n_days"] = frame["_present"]
        roll["n_valid_days"] = (
            frame["z"].notna().astype(int).rolling(window_days, min_periods=1).sum()
        )
        out = _seleccionar_emision(roll, issues, latency_days=latency_days, suffix="chl_4km")
        out["site_key"] = str(site)
        partes.append(out)
    result = pd.concat(partes, ignore_index=True)
    return result.sort_values(["site_key", "week_start"], kind="stable").reset_index(drop=True)


def _preparar_zonas(daily: pd.DataFrame, value_col: str, z_col: str) -> pd.DataFrame:
    clim = climatology_doy(
        daily,
        value_col=value_col,
        window=DAY_WINDOW,
        min_obs=MIN_OBS_DOY,
        only_prior_years=True,
    )
    return add_doy_z(
        daily,
        clim,
        value_col=value_col,
        z_col=z_col,
        z_floor=Z_FLOOR,
    )


def asof_era5_weekly(
    daily: pd.DataFrame,
    issues: pd.DatetimeIndex,
    *,
    latency_days: int = 5,
    window_days: int = 7,
) -> pd.DataFrame:
    """Features semanales as-of de ERA5 (viento, ssrd y lluvia 7 d)."""
    issues = pd.DatetimeIndex(issues).normalize()
    cols = [
        "site_key",
        "date",
        "wind",
        "ssrd",
        "tp",
        "tp7d",
        "t2m",
        "available",
        "era5_distance_deg",
    ]
    data = daily[cols].copy()
    data["date"] = pd.to_datetime(data["date"]).dt.normalize()
    data = data.sort_values(["site_key", "date"], kind="stable")
    for var, zcol in (("wind", "wind_z"), ("ssrd", "ssrd_z"), ("tp7d", "tp7d_z")):
        data = _preparar_zonas(data, var, zcol)
    partes: list[pd.DataFrame] = []
    for site, group in data.groupby("site_key", sort=False):
        g = group.set_index("date").sort_index()
        full = pd.date_range(g.index.min(), g.index.max(), freq="D")
        g = g.reindex(full)
        roll = pd.DataFrame(index=full)
        for zcol in ("wind_z", "ssrd_z", "tp7d_z"):
            roll[zcol] = g[zcol].rolling(window_days, min_periods=1).median()
        roll["wind"] = g["wind"].rolling(window_days, min_periods=1).median()
        roll["ssrd"] = g["ssrd"].rolling(window_days, min_periods=1).median() / 86400.0
        roll["tp7d"] = g["tp"].rolling(window_days, min_periods=window_days).sum()
        roll["t2m"] = g["t2m"].rolling(window_days, min_periods=1).median()
        roll["era5_available"] = g["available"].rolling(window_days, min_periods=1).mean()
        roll["era5_distance_deg"] = (
            g["era5_distance_deg"].rolling(window_days, min_periods=1).mean()
        )
        present = pd.Series(1.0, index=group["date"]).reindex(full)
        roll["era5_n_days"] = present.rolling(window_days, min_periods=1).sum()
        out = _seleccionar_emision(roll, issues, latency_days=latency_days, suffix="era5")
        out["site_key"] = str(site)
        partes.append(out)
    result = pd.concat(partes, ignore_index=True)
    return result.sort_values(["site_key", "week_start"], kind="stable").reset_index(drop=True)


def asof_physical_weekly(
    daily: pd.DataFrame,
    issues: pd.DatetimeIndex,
    *,
    latency_days: int = 60,
    window_days: int = 7,
) -> pd.DataFrame:
    """Features semanales as-of de estratificación 0–20 m (GLORYS/PHY)."""
    issues = pd.DatetimeIndex(issues).normalize()
    cols = [
        "site_key",
        "date",
        "stratification_drho",
        "stratification_available",
        "physics_distance_20m_deg",
    ]
    data = daily[cols].copy()
    data["date"] = pd.to_datetime(data["date"]).dt.normalize()
    data = data.sort_values(["site_key", "date"], kind="stable")
    data = _preparar_zonas(data, "stratification_drho", "stratification_z")
    partes: list[pd.DataFrame] = []
    for site, group in data.groupby("site_key", sort=False):
        g = group.set_index("date").sort_index()
        full = pd.date_range(g.index.min(), g.index.max(), freq="D")
        g = g.reindex(full)
        roll = pd.DataFrame(index=full)
        roll["stratification_z"] = (
            g["stratification_z"].rolling(window_days, min_periods=1).median()
        )
        roll["stratification_drho"] = (
            g["stratification_drho"].rolling(window_days, min_periods=1).median()
        )
        roll["stratification_available"] = (
            g["stratification_available"].rolling(window_days, min_periods=1).mean()
        )
        roll["physics_distance_20m_deg"] = (
            g["physics_distance_20m_deg"].rolling(window_days, min_periods=1).mean()
        )
        present = pd.Series(1.0, index=group["date"]).reindex(full)
        roll["physics_n_days"] = present.rolling(window_days, min_periods=1).sum()
        out = _seleccionar_emision(roll, issues, latency_days=latency_days, suffix="physical")
        out["site_key"] = str(site)
        partes.append(out)
    result = pd.concat(partes, ignore_index=True)
    return result.sort_values(["site_key", "week_start"], kind="stable").reset_index(drop=True)


def asof_feature_table(
    chl_daily: pd.DataFrame,
    era5_daily: pd.DataFrame,
    physical_daily: pd.DataFrame,
    sites: pd.DataFrame,
    issues: pd.DatetimeIndex,
    *,
    latency_chl: int = 8,
    latency_era5: int = 5,
    latency_physical: int = 60,
    window_days: int = 7,
) -> pd.DataFrame:
    """Ensambla la tabla semanal as-of (una fila por sitio × emisión)."""
    chl = asof_chl_4km_weekly(chl_daily, issues, latency_days=latency_chl, window_days=window_days)
    era5 = asof_era5_weekly(era5_daily, issues, latency_days=latency_era5, window_days=window_days)
    physical = asof_physical_weekly(
        physical_daily, issues, latency_days=latency_physical, window_days=window_days
    )
    meta = sites[["site_key", "evento", "rol", "acs"]].copy()
    meta["site_key"] = meta["site_key"].astype(str)
    out = chl.merge(era5, on=["site_key", "week_start"], how="left", validate="1:1")
    out = out.merge(physical, on=["site_key", "week_start"], how="left", validate="1:1")
    out = out.merge(meta, on="site_key", how="left", validate="m:1")
    out["available_at"] = out["week_start"]
    out = out.sort_values(["site_key", "week_start"], kind="stable").reset_index(drop=True)
    return out
