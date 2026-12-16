"""Clasificación del monitor semanal de condiciones observadas (pivote S4).

El monitor no emite alertas tempranas: describe la última anomalía semanal de
CHL 4 km disponible y la frescura de las fuentes. Las categorías son
descriptivas y no equivalen a una predicción ni a una alerta operacional.
"""

from __future__ import annotations

import pandas as pd

__all__ = [
    "MONITOR_COLORS",
    "MONITOR_LABELS",
    "MONITOR_STATES",
    "latest_monitor_week",
    "monitor_state",
]

MONITOR_STATES = (
    "anomalia_fuerte_sostenida",
    "anomalia_fuerte",
    "anomalia_moderada",
    "sin_anomalia",
    "sin_dato",
)

MONITOR_LABELS = {
    "sin_dato": "Sin dato",
    "sin_anomalia": "Sin anomalía",
    "anomalia_moderada": "Anomalía moderada",
    "anomalia_fuerte": "Anomalía fuerte",
    "anomalia_fuerte_sostenida": "Anomalía fuerte sostenida",
}

MONITOR_COLORS = {
    "sin_dato": "#9ca3af",
    "sin_anomalia": "#2f855a",
    "anomalia_moderada": "#d69e2e",
    "anomalia_fuerte": "#dd6b20",
    "anomalia_fuerte_sostenida": "#c53030",
}


def monitor_state(
    z_chl: float,
    coverage_frac: float,
    persistence_weeks: float = 0,
    *,
    coverage_min: float = 0.15,
) -> str:
    """Categoría descriptiva del último corte semanal de CHL 4 km."""
    if pd.isna(z_chl) or pd.isna(coverage_frac) or float(coverage_frac) < coverage_min:
        return "sin_dato"
    z = float(z_chl)
    if z >= 2.0:
        if pd.notna(persistence_weeks) and float(persistence_weeks) >= 2:
            return "anomalia_fuerte_sostenida"
        return "anomalia_fuerte"
    if z >= 1.0:
        return "anomalia_moderada"
    return "sin_anomalia"


def latest_monitor_week(
    asof: pd.DataFrame,
    sites: pd.DataFrame,
    *,
    week: str | pd.Timestamp | None = None,
    coverage_min: float = 0.15,
) -> pd.DataFrame:
    """Último corte por sitio con metadatos del catálogo C4 y estado descriptivo."""
    required = {"site_key", "week_start", "z_chl", "coverage_frac"}
    if missing := required - set(asof.columns):
        raise ValueError(f"faltan columnas en as-of: {sorted(missing)}")
    data = asof.copy()
    data["week_start"] = pd.to_datetime(data["week_start"]).dt.normalize()
    fecha = pd.Timestamp(week) if week is not None else data["week_start"].max()
    sub = data.loc[data["week_start"].eq(fecha)].copy()
    if sub.empty:
        raise ValueError(f"no hay emisiones para {fecha.date()}")
    meta = sites[["site_key", "lat", "lon"]].copy()
    meta["site_key"] = meta["site_key"].astype(str)
    for col in ("evento", "rol", "acs"):
        if col not in sub.columns and col in sites.columns:
            meta[col] = sites[col]
    out = sub.merge(meta, on="site_key", how="left", validate="m:1")
    if "persistencia_chl" not in out:
        out["persistencia_chl"] = 0
    out["estado"] = [
        monitor_state(z, c, p, coverage_min=coverage_min)
        for z, c, p in zip(out["z_chl"], out["coverage_frac"], out["persistencia_chl"], strict=True)
    ]
    out["estado_label"] = out["estado"].map(MONITOR_LABELS)
    orden = {estado: i for i, estado in enumerate(MONITOR_STATES)}
    out["_orden"] = out["estado"].map(orden).fillna(len(orden))
    out = out.sort_values(["_orden", "z_chl"], ascending=[True, False], kind="stable")
    return out.drop(columns="_orden").reset_index(drop=True)
