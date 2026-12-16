"""Climatología y anomalías de CHL por sitio (S3, E3.1/E2.6).

La definición sigue ``PLAN.md`` §7.1: se transforma CHL a
``log10(CHL + 0.1)``, se estima una mediana y un MAD escalado en una ventana
de ±15 días alrededor del día del año y se calcula ``z``. Para el producto
mensual de 300 m la ventana se aplica por mes calendario, que es la resolución
natural del dato.

La climatología se construye **excluyendo el año de la observación** (leave
one year out). Así el evento de 2026 no entra en su propia línea base y el de
2021 tampoco; el backtest ``as-of`` de S4 reemplazará esta línea base por una
construida solo con años anteriores.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from fan_risk.anomaly import MAD_TO_SIGMA

__all__ = [
    "DAY_WINDOW",
    "MIN_OBS_DAILY",
    "MIN_OBS_DOY",
    "MIN_OBS_MONTHLY",
    "Z_FLOOR",
    "add_daily_anomaly",
    "add_doy_z",
    "add_monthly_anomaly",
    "circular_doy_distance",
    "climatology_doy",
    "climatology_month",
    "monthly_anomalies",
    "weekly_anomalies",
]

#: Ventana de días a cada lado del día del año (PLAN.md §7.1).
DAY_WINDOW = 15

#: Mínimo de observaciones para estimar una línea base diaria/mensual.
MIN_OBS_DAILY = 10
MIN_OBS_MONTHLY = 3
#: Mínimo para la climatología diaria de variables continuas (ERA5, ΔT):
#: exige al menos un mes de días equivalentes entre los años base.
MIN_OBS_DOY = 30

#: Piso de la dispersión robusta. Evita z explotando con MAD≈0 (PLAN.md §7.1).
Z_FLOOR = 0.25


def circular_doy_distance(doy: np.ndarray, target: int, *, days: int = 366) -> np.ndarray:
    """Distancia circular en días entre ``doy`` y ``target`` (1..``days``)."""
    arr = np.asarray(doy, dtype="int64")
    diff = np.abs(arr - int(target))
    return np.minimum(diff, days - diff)


def _stats(values: np.ndarray) -> tuple[float, float, float, int]:
    vals = np.asarray(values, dtype="float64")
    vals = vals[np.isfinite(vals)]
    n = int(vals.size)
    if n == 0:
        return (np.nan, np.nan, np.nan, 0)
    center = float(np.median(vals))
    mad = float(np.median(np.abs(vals - center)))
    scale = MAD_TO_SIGMA * mad
    p90 = float(np.percentile(vals, 90))
    return (center, scale, p90, n)


def climatology_doy(
    df: pd.DataFrame,
    *,
    site_col: str = "site_key",
    date_col: str = "date",
    value_col: str = "log_chl",
    window: int = DAY_WINDOW,
    min_obs: int = MIN_OBS_DAILY,
    exclude_same_year: bool = True,
    only_prior_years: bool = False,
) -> pd.DataFrame:
    """Mediana/MAD por día del año y año objetivo.

    Con ``only_prior_years=True`` la línea base usa solo años estrictamente
    anteriores al año objetivo (as-of). El valor por defecto mantiene el
    leave-one-year-out retrospectivo de E3.

    Returns
    -------
    pandas.DataFrame
        Columnas ``site_col``, ``year``, ``doy``, ``center``, ``scale``,
        ``p90`` y ``n_obs``. ``scale`` es ``1.4826 * MAD``; el consumidor
        aplica el piso ``Z_FLOOR`` al calcular ``z``.
    """
    required = {site_col, date_col, value_col}
    if missing := required - set(df.columns):
        raise ValueError(f"faltan columnas: {sorted(missing)}")

    data = df[[site_col, date_col, value_col]].copy()
    data[date_col] = pd.to_datetime(data[date_col])
    data = data.dropna(subset=[date_col, value_col])
    data["year"] = data[date_col].dt.year.astype("int64")
    data["doy"] = data[date_col].dt.day_of_year.astype("int64")

    targets = data[[site_col, "year", "doy"]].drop_duplicates()
    out: list[dict] = []
    for site, site_df in data.groupby(site_col, sort=False):
        site_targets = targets[targets[site_col] == site]
        bd_all = site_df["doy"].to_numpy(dtype="int64")
        by_all = site_df["year"].to_numpy(dtype="int64")
        bv_all = site_df[value_col].to_numpy(dtype="float64")
        for year, year_targets in site_targets.groupby("year", sort=False):
            year = int(year)
            if only_prior_years:
                base_mask = by_all < year
            elif exclude_same_year:
                base_mask = by_all != year
            else:
                base_mask = np.ones_like(by_all, dtype=bool)
            bd = bd_all[base_mask]
            bv = bv_all[base_mask]
            for doy, _ in year_targets.groupby("doy", sort=True):
                vals = bv[circular_doy_distance(bd, int(doy)) <= window]
                center, scale, p90, n = _stats(vals)
                out.append(
                    {
                        site_col: site,
                        "year": year,
                        "doy": int(doy),
                        "center": center,
                        "scale": scale,
                        "p90": p90,
                        "n_obs": n if n >= min_obs else n,
                    }
                )
    result = pd.DataFrame(out)
    if result.empty:
        return result
    # Si no hay mínimo de observaciones, no se estima línea base: NaN, no 0.
    insufficient = result["n_obs"] < min_obs
    result.loc[insufficient, ["center", "scale", "p90"]] = np.nan
    return result


def climatology_month(
    df: pd.DataFrame,
    *,
    site_col: str = "site_key",
    date_col: str = "month_start",
    value_col: str = "log_chl",
    min_obs: int = MIN_OBS_MONTHLY,
    exclude_same_year: bool = True,
    only_prior_years: bool = False,
) -> pd.DataFrame:
    """Mediana/MAD por mes calendario y año objetivo (para 300 m mensual)."""
    required = {site_col, date_col, value_col}
    if missing := required - set(df.columns):
        raise ValueError(f"faltan columnas: {sorted(missing)}")

    data = df[[site_col, date_col, value_col]].copy()
    data[date_col] = pd.to_datetime(data[date_col])
    data = data.dropna(subset=[date_col, value_col])
    data["year"] = data[date_col].dt.year.astype("int64")
    data["month"] = data[date_col].dt.month.astype("int64")

    targets = data[[site_col, "year", "month"]].drop_duplicates()
    out: list[dict] = []
    for site, site_df in data.groupby(site_col, sort=False):
        site_targets = targets[targets[site_col] == site]
        bm_all = site_df["month"].to_numpy(dtype="int64")
        by_all = site_df["year"].to_numpy(dtype="int64")
        bv_all = site_df[value_col].to_numpy(dtype="float64")
        for year, year_targets in site_targets.groupby("year", sort=False):
            year = int(year)
            if only_prior_years:
                base_mask = by_all < year
            elif exclude_same_year:
                base_mask = by_all != year
            else:
                base_mask = np.ones_like(by_all, dtype=bool)
            bm = bm_all[base_mask]
            bv = bv_all[base_mask]
            for month in sorted(year_targets["month"].unique()):
                vals = bv[bm == int(month)]
                center, scale, p90, n = _stats(vals)
                out.append(
                    {
                        site_col: site,
                        "year": year,
                        "month": int(month),
                        "center": center,
                        "scale": scale,
                        "p90": p90,
                        "n_obs": n,
                    }
                )
    result = pd.DataFrame(out)
    if result.empty:
        return result
    insufficient = result["n_obs"] < min_obs
    result.loc[insufficient, ["center", "scale", "p90"]] = np.nan
    return result


def add_doy_z(
    df: pd.DataFrame,
    clim: pd.DataFrame,
    *,
    value_col: str,
    z_col: str | None = None,
    site_col: str = "site_key",
    date_col: str = "date",
    z_floor: float = Z_FLOOR,
) -> pd.DataFrame:
    """Agrega ``z`` a una variable continua diaria con climatología por día del año.

    Es el mismo estimador robusto que la anomalía de CHL (mediana y MAD
    escalado en ±``DAY_WINDOW`` días, ``z = (valor - center) / max(scale,
    z_floor)``) pero sin transformación logarítmica: se usa para viento,
    radiación, lluvia acumulada y estratificación. ``clim`` se calcula con
    :func:`climatology_doy` sobre ``value_col``. No imputa: si falta el valor
    o la línea base (p. ej. ``n_obs < min_obs``), ``z`` queda ``NaN``.
    """
    data = df.copy()
    data[date_col] = pd.to_datetime(data[date_col])
    data["year"] = data[date_col].dt.year.astype("int64")
    data["doy"] = data[date_col].dt.day_of_year.astype("int64")
    out_col = z_col or f"z_{value_col}"
    if clim.empty:
        # Sin filas base (p. ej. la columna de valor es toda NaN) no se imputa.
        data[out_col] = np.nan
        return data
    base = clim[[site_col, "year", "doy", "center", "scale", "p90", "n_obs"]].rename(
        columns={
            "center": "_clim_center",
            "scale": "_clim_scale",
            "p90": "_clim_p90",
            "n_obs": "_clim_n_obs",
        }
    )
    merged = data.merge(base, on=[site_col, "year", "doy"], how="left", validate="m:1")
    scale = _effective_scale(merged["_clim_scale"], z_floor)
    merged[out_col] = (merged[value_col] - merged["_clim_center"]) / scale
    return merged.drop(columns=["_clim_center", "_clim_scale", "_clim_p90", "_clim_n_obs"])


def _effective_scale(scale: pd.Series, z_floor: float) -> pd.Series:
    return scale.where(scale > 0, z_floor).fillna(z_floor)


def add_daily_anomaly(
    daily: pd.DataFrame,
    clim: pd.DataFrame,
    *,
    site_col: str = "site_key",
    date_col: str = "date",
    z_floor: float = Z_FLOOR,
) -> pd.DataFrame:
    """Agrega ``center``, ``scale``, ``p90``, ``z`` y ``anom_ratio`` a una tabla diaria."""
    data = daily.copy()
    data[date_col] = pd.to_datetime(data[date_col])
    data["year"] = data[date_col].dt.year.astype("int64")
    data["doy"] = data[date_col].dt.day_of_year.astype("int64")
    merged = data.merge(
        clim,
        on=[site_col, "year", "doy"],
        how="left",
        suffixes=("", "_clim"),
        validate="m:1",
    )
    scale = _effective_scale(merged["scale"], z_floor)
    merged["z"] = (merged["log_chl"] - merged["center"]) / scale
    merged["anom_ratio"] = merged["chl_median"] / merged["p90"].where(merged["p90"] > 0)
    return merged


def add_monthly_anomaly(
    monthly: pd.DataFrame,
    clim: pd.DataFrame,
    *,
    site_col: str = "site_key",
    month_col: str = "month_start",
    z_floor: float = Z_FLOOR,
) -> pd.DataFrame:
    """Igual que :func:`add_daily_anomaly` para la tabla mensual 300 m."""
    data = monthly.copy()
    data[month_col] = pd.to_datetime(data[month_col])
    data["year"] = data[month_col].dt.year.astype("int64")
    data["month"] = data[month_col].dt.month.astype("int64")
    merged = data.merge(
        clim,
        on=[site_col, "year", "month"],
        how="left",
        suffixes=("", "_clim"),
        validate="m:1",
    )
    scale = _effective_scale(merged["scale"], z_floor)
    merged["z"] = (merged["log_chl"] - merged["center"]) / scale
    merged["anom_ratio"] = merged["chl_median"] / merged["p90"].where(merged["p90"] > 0)
    return merged


def weekly_anomalies(
    daily: pd.DataFrame,
    *,
    site_col: str = "site_key",
    date_col: str = "date",
    value_col: str = "chl_median",
) -> pd.DataFrame:
    """Agrega anomalías diarias por sitio a semanas ISO (lunes como inicio)."""
    data = daily.copy()
    data[date_col] = pd.to_datetime(data[date_col])
    data["week_start"] = (
        data[date_col] - pd.to_timedelta(data[date_col].dt.day_of_week, unit="D")
    ).dt.normalize()

    def q90(s: pd.Series) -> float:
        valid = s.dropna()
        return float(valid.quantile(0.9)) if len(valid) else np.nan

    def frac_gt2(s: pd.Series) -> float:
        valid = s.dropna()
        return float((valid > 2).mean()) if len(valid) else np.nan

    grouped = data.groupby([site_col, "week_start"], sort=True)
    out = grouped.agg(
        chl_median=(value_col, "median"),
        z_median=("z", "median"),
        z_p90=("z", q90),
        frac_z_gt2=("z", frac_gt2),
        n_days=(date_col, "nunique"),
        n_valid_days=("z", lambda s: int(s.notna().sum())),
        coverage_frac=("coverage_frac", "mean"),
        land_frac=("land_frac", "mean"),
        n_valid_pixels=("n_valid_pixels", "sum"),
    ).reset_index()
    return out


def monthly_anomalies(
    monthly: pd.DataFrame,
    *,
    site_col: str = "site_key",
    month_col: str = "month_start",
) -> pd.DataFrame:
    """Renombra y ordena la tabla mensual de anomalías para los marts."""
    data = monthly.rename(columns={month_col: "month_start"}).copy()
    columns = [
        site_col,
        "month_start",
        "chl_median",
        "z",
        "anom_ratio",
        "coverage_frac",
        "land_frac",
        "n_valid_pixels",
    ]
    return (
        data[columns].sort_values([site_col, "month_start"], kind="stable").reset_index(drop=True)
    )
