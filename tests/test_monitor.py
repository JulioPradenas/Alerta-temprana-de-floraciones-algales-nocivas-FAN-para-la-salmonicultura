"""Tests del monitor semanal (pivote S4)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from fan_risk.monitor import latest_monitor_week, monitor_state


def test_monitor_state_es_descriptivo_y_no_imputa():
    assert monitor_state(np.nan, 0.5) == "sin_dato"
    assert monitor_state(3.0, 0.1) == "sin_dato"
    assert monitor_state(0.5, 0.5) == "sin_anomalia"
    assert monitor_state(1.0, 0.5) == "anomalia_moderada"
    assert monitor_state(2.0, 0.5, 0) == "anomalia_fuerte"
    assert monitor_state(2.0, 0.5, 2) == "anomalia_fuerte_sostenida"


def test_latest_monitor_week_selecciona_ultimo_corte_y_ordena():
    week1 = pd.Timestamp("2026-12-07")
    week2 = pd.Timestamp("2026-12-14")
    asof = pd.DataFrame(
        {
            "site_key": ["A", "A", "B", "C"],
            "evento": ["e", "e", "e", "e"],
            "rol": ["caso", "caso", "control", "caso"],
            "acs": ["1", "1", "1", "1"],
            "week_start": [week1, week2, week2, week2],
            "z_chl": [0.1, 2.5, np.nan, 2.5],
            "coverage_frac": [0.5, 0.5, 0.0, 0.5],
            "persistencia_chl": [0, 1, 0, 2],
            "cutoff_chl_4km": [pd.Timestamp("2026-11-29")] * 3 + [pd.Timestamp("2026-12-06")],
            "cutoff_physical": [pd.Timestamp("2026-10-08")] * 3 + [pd.Timestamp("2026-10-15")],
        }
    )
    sites = pd.DataFrame(
        {"site_key": ["A", "B", "C"], "lat": [-42.0, -42.1, -42.2], "lon": [-72.0, -72.1, -72.2]}
    )
    out = latest_monitor_week(asof, sites)
    assert set(out["week_start"]) == {week2}
    assert len(out) == 3
    estados = out.set_index("site_key")["estado"]
    assert estados["A"] == "anomalia_fuerte"
    assert estados["B"] == "sin_dato"
    assert estados["C"] == "anomalia_fuerte_sostenida"
    # Orden: primero la anomalía sostenida, luego la fuerte, al final sin dato.
    assert out["site_key"].tolist() == ["C", "A", "B"]
