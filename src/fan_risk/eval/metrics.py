"""Métricas del backtest as-of (S4, E4.2).

Se reportan estudio de casos, recall por evento, lead time, carga de alertas y
comparaciones descriptivas. Con tres eventos no se reporta AUC ni accuracy;
el nivel ``sin_dato`` no cuenta como evidencia de ausencia de riesgo.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = [
    "alert_flags",
    "event_rule_metrics",
    "rule_summary",
    "sensitivity_table",
]


def alert_flags(
    frame: pd.DataFrame,
    *,
    z_threshold: float,
    persistence_weeks: int,
    coverage_min: float,
    site_col: str = "site_key",
    date_col: str = "week_start",
    variable: str = "z_chl",
    coverage_col: str = "coverage_frac",
) -> pd.Series:
    """Alerta si ``variable ≥ z_threshold`` durante ``persistence_weeks`` semanas.

    La persistencia se cuenta en semanas exactamente a 7 días y solo se
    confirma alerta en la semana con cobertura suficiente.
    """
    ordered = frame.sort_values([site_col, date_col], kind="stable")
    flags = pd.Series(False, index=ordered.index, dtype=bool)
    for _, group in ordered.groupby(site_col, sort=False):
        anterior = None
        racha = 0
        for idx, row in group.iterrows():
            fecha = pd.Timestamp(row[date_col])
            valor = row[variable]
            if pd.notna(valor) and float(valor) >= z_threshold:
                if anterior is not None and (fecha - anterior).days == 7:
                    racha += 1
                else:
                    racha = 1
            else:
                racha = 0
            flags.loc[idx] = bool(
                racha >= persistence_weeks
                and pd.notna(row[coverage_col])
                and float(row[coverage_col]) >= coverage_min
            )
            anterior = fecha
    return flags.reindex(frame.index)


def _target_rows(
    scored: pd.DataFrame,
    event_id: str,
    event_date: pd.Timestamp,
    lead_window: tuple[int, int],
) -> pd.DataFrame:
    lo, hi = lead_window
    fechas = scored["week_start"]
    return scored[
        (scored["evento"] == event_id)
        & (fechas >= event_date - pd.Timedelta(days=hi))
        & (fechas <= event_date - pd.Timedelta(days=lo))
    ]


def event_rule_metrics(
    scored: pd.DataFrame,
    events: dict,
    flags: pd.Series,
    evaluable: pd.Series,
    *,
    lead_window: tuple[int, int] = (7, 14),
) -> pd.DataFrame:
    """Una fila por evento con alerta, lead time y conteos de casos/controles."""
    filas: list[dict] = []
    flags = flags.reindex(scored.index).fillna(False).astype(bool)
    evaluable = evaluable.reindex(scored.index).fillna(False).astype(bool)
    for event_id, cfg in events.items():
        fecha = pd.Timestamp(cfg["date"])
        target = _target_rows(scored, event_id, fecha, lead_window)
        casos = target[target["rol"] == "caso"]
        controles = target[target["rol"] == "control"]
        catalogo = scored[scored["evento"] == event_id]
        n_casos_catalogo = int(catalogo.loc[catalogo["rol"] == "caso", "site_key"].nunique())
        n_controles_catalogo = int(catalogo.loc[catalogo["rol"] == "control", "site_key"].nunique())
        alerta_casos = casos[flags.loc[casos.index]]
        alerta_controles = controles[flags.loc[controles.index]]
        evaluable_casos = casos[evaluable.loc[casos.index]]
        lead = np.nan
        if not alerta_casos.empty:
            primera = alerta_casos["week_start"].min()
            lead = float((fecha - primera).days)
        previos = _target_rows(scored, event_id, fecha, (0, 30))
        casos_previos = previos[previos["rol"] == "caso"]
        alerta_previas = casos_previos[flags.loc[casos_previos.index]]
        lead_previo = np.nan
        if not alerta_previas.empty:
            lead_previo = float((fecha - alerta_previas["week_start"].min()).days)
        filas.append(
            {
                "evento": event_id,
                "fecha_evento": fecha,
                "date_exact": bool(cfg.get("date_exact", True)),
                "n_emisiones_ventana": int(casos["week_start"].nunique()) if not casos.empty else 0,
                "evaluable": bool(not evaluable_casos.empty),
                "n_casos_sitio_semana": int(len(casos)),
                "n_casos_evaluables": int(len(evaluable_casos)),
                "n_casos_alertados_sitio_semana": int(len(alerta_casos)),
                "n_casos_alertados": int(alerta_casos["site_key"].nunique()),
                "n_casos": n_casos_catalogo,
                "n_controles_sitio_semana": int(len(controles)),
                "n_controles_alertados_sitio_semana": int(len(alerta_controles)),
                "n_controles_alertados": int(alerta_controles["site_key"].nunique()),
                "n_controles": n_controles_catalogo,
                "alerta_en_ventana": bool(not alerta_casos.empty),
                "lead_time_dias": lead,
                "alerta_previa_30d": bool(not alerta_previas.empty),
                "lead_time_previo_30d_dias": lead_previo,
            }
        )
    out = pd.DataFrame(filas)
    if not out.empty:
        out["evaluable"] = out["evaluable"].astype(bool)
    return out


def _event_excluded(
    scored: pd.DataFrame,
    events: dict,
    *,
    exclusion_days: int,
) -> pd.Series:
    excluded = pd.Series(False, index=scored.index)
    for event_id, cfg in events.items():
        fecha = pd.Timestamp(cfg["date"])
        mask = (scored["evento"] == event_id) & scored["week_start"].between(
            fecha - pd.Timedelta(days=exclusion_days),
            fecha + pd.Timedelta(days=exclusion_days),
        )
        excluded |= mask
    return excluded


def rule_summary(
    scored: pd.DataFrame,
    events: dict,
    flags: pd.Series,
    evaluable: pd.Series,
    *,
    load_period: tuple[str, str],
    exclusion_days: int = 14,
    lead_window: tuple[int, int] = (7, 14),
    rule: str = "",
) -> dict:
    """Resumen de una regla: eventos, recall y carga fuera de eventos."""
    flags = flags.reindex(scored.index).fillna(False).astype(bool)
    evaluable = evaluable.reindex(scored.index).fillna(False).astype(bool)
    ev = event_rule_metrics(scored, events, flags, evaluable, lead_window=lead_window)
    ev_eval = ev[ev["evaluable"]] if not ev.empty else ev
    recall = float(ev_eval["alerta_en_ventana"].mean()) if len(ev_eval) else float("nan")
    inicio, fin = (pd.Timestamp(x) for x in load_period)
    en_periodo = scored["week_start"].between(inicio, fin)
    excluded = _event_excluded(scored, events, exclusion_days=exclusion_days)
    fuera = evaluable & en_periodo & ~excluded
    n_eval = int(fuera.sum())
    n_flag = int((flags & fuera).sum())
    return {
        "regla": rule,
        "eventos_evaluables": int(ev["evaluable"].sum()) if not ev.empty else 0,
        "eventos_alertados": int(ev_eval["alerta_en_ventana"].sum()) if len(ev_eval) else 0,
        "recall": recall,
        "n_sitio_semana_fuera_eventos": n_eval,
        "n_senales_fuera_eventos": n_flag,
        "tasa_senal_fuera_eventos": (n_flag / n_eval) if n_eval else float("nan"),
        "eventos": ev,
    }


def sensitivity_table(
    scored: pd.DataFrame,
    events: dict,
    *,
    z_thresholds: list[float],
    persistences: list[int],
    coverage_min: float,
    load_period: tuple[str, str],
    exclusion_days: int = 14,
    lead_window: tuple[int, int] = (7, 14),
) -> pd.DataFrame:
    """Barrido de umbral de z y persistencia (E4.2)."""
    evaluable = (
        scored["z_chl"].notna()
        & scored["coverage_frac"].notna()
        & (scored["coverage_frac"] >= coverage_min)
    )
    filas: list[dict] = []
    for z in z_thresholds:
        for p in persistences:
            flags = alert_flags(
                scored,
                z_threshold=float(z),
                persistence_weeks=int(p),
                coverage_min=coverage_min,
            )
            res = rule_summary(
                scored,
                events,
                flags,
                evaluable,
                load_period=load_period,
                exclusion_days=exclusion_days,
                lead_window=lead_window,
                rule=f"z>={z:.1f};persistencia={p}",
            )
            filas.append(
                {
                    "z_threshold": float(z),
                    "persistencia": int(p),
                    "eventos_evaluables": res["eventos_evaluables"],
                    "eventos_alertados": res["eventos_alertados"],
                    "recall": res["recall"],
                    "n_alertas_fuera_eventos": res["n_senales_fuera_eventos"],
                    "tasa_alerta_fuera_eventos": res["tasa_senal_fuera_eventos"],
                }
            )
    return pd.DataFrame(filas)
