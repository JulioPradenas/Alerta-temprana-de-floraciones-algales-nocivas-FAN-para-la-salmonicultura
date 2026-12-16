"""Tests del registro prospectivo 2026–27 (sin red)."""

from __future__ import annotations

import importlib.util
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def _modulo(nombre: str, archivo: str):
    spec = importlib.util.spec_from_file_location(nombre, ROOT / "scripts" / archivo)
    assert spec and spec.loader
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _latest(emision: str) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "week_start": pd.to_datetime([emision, emision]),
            "cutoff_chl_4km": pd.to_datetime(["2026-12-19", "2026-12-19"]),
            "site_key": ["A", "B"],
            "evento": ["e", "e"],
            "rol": ["caso", "control"],
            "acs": ["1", "1"],
            "estado": ["anomalia_fuerte", "sin_anomalia"],
            "z_chl": [2.5, 0.2],
            "coverage_frac": [0.5, 0.5],
            "persistencia_chl": [1, 0],
            "source_chl": ["nrt_4km", "nrt_4km"],
        }
    )


def test_log_solo_desde_2026_12_21_y_es_idempotente(tmp_path):
    mod = _modulo("record_prospective_log", "record_prospective_log.py")
    log = tmp_path / "log.csv"
    protocol = ROOT / "docs" / "protocolo_prospectivo.md"
    n = mod.append_emission(
        latest=_latest("2026-12-14"),
        manifest={"emision": "2026-12-14"},
        log_path=log,
        protocol_sha="x" * 64,
        start_date=date(2026, 12, 21),
    )
    assert n == 0
    n = mod.append_emission(
        latest=_latest("2026-12-21"),
        manifest={"emision": "2026-12-21"},
        log_path=log,
        protocol_sha="x" * 64,
        start_date=date(2026, 12, 21),
    )
    assert n == 2
    n = mod.append_emission(
        latest=_latest("2026-12-21"),
        manifest={"emision": "2026-12-21"},
        log_path=log,
        protocol_sha="x" * 64,
        start_date=date(2026, 12, 21),
    )
    assert n == 0
    data = pd.read_csv(log)
    assert len(data) == 2
    assert set(data["source_chl"]) == {"nrt_4km"}
    assert data["protocol_sha256"].nunique() == 1
    assert protocol.exists()


def test_reporte_inicial_sin_emisiones(tmp_path):
    mod = _modulo("render_prospective_report", "render_prospective_report.py")
    log = tmp_path / "log.csv"
    out = tmp_path / "estado.md"
    outcomes = ROOT / "reports" / "prospective" / "eventos_oficiales.csv"
    mod.main(
        [
            "render_prospective_report.py",
            "--log",
            str(log),
            "--out",
            str(out),
            "--outcomes",
            str(outcomes),
            "--protocol",
            str(ROOT / "docs" / "protocolo_prospectivo.md"),
        ]
    )
    text = out.read_text(encoding="utf-8")
    assert "Aún no hay emisiones prospectivas" in text
    assert "2026-12-21" in text
