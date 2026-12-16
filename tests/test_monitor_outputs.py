"""Tests de sincronización de los artefactos S6 con el protocolo."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "docs" / "protocolo_monitoreo.md"
DASHBOARD = ROOT / "reports" / "dashboard" / "index.html"
BULLETIN = ROOT / "reports" / "monitor_semanal.md"
MANIFEST = ROOT / "reports" / "monitor_weekly_manifest.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_artefactos_sincronizados_con_hash_del_protocolo():
    protocol_sha = _sha256(PROTOCOL)
    dashboard = DASHBOARD.read_text(encoding="utf-8")
    bulletin = BULLETIN.read_text(encoding="utf-8")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert protocol_sha in dashboard
    assert protocol_sha in bulletin
    assert manifest["protocol_sha256"] == protocol_sha
    assert manifest["protocol_version"] == "1.1"
    assert manifest["chl_source"] == "CHL 4 km NRT"
    assert all(manifest["checks"].values())


def test_dashboard_v1_tiene_metodologia_acs_y_disclaimer():
    text = DASHBOARD.read_text(encoding="utf-8")
    for token in (
        "Metodología",
        "Resumen por ACS",
        "Casos históricos — fichas de evento",
        "CHL 4 km NRT",
        "no es alerta temprana validada",
        "No es una alerta oficial",
        "Estudio de factibilidad S4",
    ):
        assert token in text
    assert "protocolo_monitoreo.md" in text


def test_boletin_tiene_protocolo_disclaimer_y_acs():
    text = BULLETIN.read_text(encoding="utf-8")
    assert "SHA-256" in text
    assert "no es alerta temprana validada" in text.lower()
    assert "CHL 4 km NRT" in text
    assert "## Metodología" in text
    assert "**Disclaimer:**" in text
    assert "| Centro | Evento | Rol | ACS |" in text


def test_manifest_hashes_de_artefactos_coinciden():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["artifacts"]["dashboard"]["sha256"] == _sha256(DASHBOARD)
    assert manifest["artifacts"]["bulletin"]["sha256"] == _sha256(BULLETIN)
