"""Tests puros del corte operativo NRT (sin red ni datos reales)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_nrt_live_monitor.py"


def _modulo():
    spec = importlib.util.spec_from_file_location("build_nrt_live_monitor", SCRIPT)
    assert spec and spec.loader
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_ultima_emision_usa_el_ultimo_lunes_con_corte_disponible():
    mod = _modulo()
    assert mod._latest_issue(pd.Series(pd.to_datetime(["2026-12-13"])), 2) == pd.Timestamp(
        "2026-12-14"
    )
    assert mod._latest_issue(pd.Series(pd.to_datetime(["2026-12-06"])), 8) == pd.Timestamp(
        "2026-12-14"
    )


def test_persistencia_cuenta_semanas_consecutivas_z_dos():
    mod = _modulo()
    weekly = pd.DataFrame(
        {
            "site_key": ["A", "A", "A", "B", "B"],
            "week_start": pd.to_datetime(
                ["2026-11-30", "2026-12-07", "2026-12-14", "2026-12-07", "2026-12-14"]
            ),
            "z_chl": [2.5, 2.1, 2.2, 2.0, 0.5],
            "coverage_frac": [0.5, 0.5, 0.5, 0.1, 0.5],
        }
    )
    out = mod._persistencia_semanal(weekly).sort_values(["site_key", "week_start"])
    assert out["persistencia_chl"].tolist() == [1, 2, 3, 0, 0]
