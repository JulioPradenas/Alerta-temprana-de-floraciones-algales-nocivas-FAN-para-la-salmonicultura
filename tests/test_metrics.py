"""Tests de métricas del backtest as-of (S4, E4.2)."""

from __future__ import annotations

import pandas as pd

from fan_risk.eval.metrics import (
    alert_flags,
    event_rule_metrics,
    rule_summary,
    sensitivity_table,
)


def _semanas() -> pd.DatetimeIndex:
    return pd.date_range("2021-03-01", "2021-06-14", freq="7D")


def _scored() -> pd.DataFrame:
    issues = _semanas()
    sites = [
        ("A", "caso", "e1"),
        ("B", "control", "e1"),
        ("C", "caso", "e2"),
        ("D", "control", "e2"),
    ]
    filas = []
    for issue in issues:
        for site, rol, evento in sites:
            filas.append(
                {
                    "site_key": site,
                    "rol": rol,
                    "evento": evento,
                    "week_start": issue,
                    "z_chl": 0.2,
                    "coverage_frac": 0.5,
                }
            )
    df = pd.DataFrame(filas)
    return df.sort_values(["site_key", "week_start"], kind="stable").reset_index(drop=True)


EVENTOS = {
    "e1": {"date": "2021-04-02", "date_exact": True},
    "e2": {"date": "2021-06-04", "date_exact": True},
}


def test_alert_flags_exige_persistencia_en_semanas_exactas():
    df = pd.DataFrame(
        {
            "site_key": "A",
            "week_start": pd.date_range("2021-03-01", periods=4, freq="7D"),
            "z_chl": [2.5, 2.5, 0.1, 2.5],
            "coverage_frac": 0.5,
        }
    )
    flags = alert_flags(df, z_threshold=2.0, persistence_weeks=2, coverage_min=0.15)
    assert flags.tolist() == [False, True, False, False]


def test_eventos_recall_y_lead_time_por_sitio():
    scored = _scored()
    flags = pd.Series(False, index=scored.index)
    objetivo = (scored["site_key"] == "A") & (scored["week_start"] == pd.Timestamp("2021-03-22"))
    flags.loc[objetivo] = True
    evaluable = scored["z_chl"].notna() & (scored["coverage_frac"] >= 0.15)
    out = event_rule_metrics(scored, EVENTOS, flags, evaluable)
    fila = out.set_index("evento")
    assert fila.loc["e1", "evaluable"]
    assert fila.loc["e1", "alerta_en_ventana"]
    assert fila.loc["e1", "lead_time_dias"] == 11
    assert fila.loc["e1", "n_casos_alertados"] == 1
    assert fila.loc["e2", "evaluable"]
    assert not fila.loc["e2", "alerta_en_ventana"]


def test_recall_y_carga_excluyen_sin_dato_y_ventana_de_evento():
    scored = _scored()
    flags = pd.Series(False, index=scored.index)
    flags.loc[
        (scored["site_key"] == "A") & (scored["week_start"] == pd.Timestamp("2021-03-22"))
    ] = True
    evaluable = scored["z_chl"].notna() & (scored["coverage_frac"] >= 0.15)
    res = rule_summary(
        scored,
        EVENTOS,
        flags,
        evaluable,
        load_period=("2021-03-01", "2021-06-14"),
        exclusion_days=14,
        rule="test",
    )
    assert res["eventos_evaluables"] == 2
    assert res["eventos_alertados"] == 1
    assert res["recall"] == 0.5
    # La única señal está dentro de la ventana excluida del evento e1.
    assert res["n_senales_fuera_eventos"] == 0
    assert res["tasa_senal_fuera_eventos"] == 0.0


def test_sensibilidad_devuelve_grilla_con_recall_y_carga():
    scored = _scored()
    scored.loc[
        (scored["site_key"] == "A")
        & (scored["week_start"].isin(pd.to_datetime(["2021-03-15", "2021-03-22"]))),
        "z_chl",
    ] = 2.5
    out = sensitivity_table(
        scored,
        EVENTOS,
        z_thresholds=[1.5, 2.0],
        persistences=[1, 2],
        coverage_min=0.15,
        load_period=("2021-03-01", "2021-06-14"),
    )
    assert len(out) == 4
    assert {"recall", "tasa_alerta_fuera_eventos"} <= set(out.columns)
    # Con persistencia 1 la alerta de e1 aparece; con persistencia 2 depende
    # de que las dos semanas altas estén en la ventana de 7–14 días.
    assert out.loc[out["persistencia"].eq(1), "recall"].max() == 0.5
