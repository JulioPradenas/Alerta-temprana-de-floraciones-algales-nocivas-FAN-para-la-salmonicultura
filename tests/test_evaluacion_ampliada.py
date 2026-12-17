"""Contrato mínimo del pre-registro de la evaluación ampliada (sin resultados)."""

from __future__ import annotations

import hashlib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_hash_del_protocolo_coincide():
    protocolo = ROOT / "docs/protocolo_evaluacion_ampliada.md"
    huella = (ROOT / "docs/protocolo_evaluacion_ampliada.sha256").read_text().split()[0]
    assert hashlib.sha256(protocolo.read_bytes()).hexdigest() == huella


def test_config_tiene_las_tres_cohortes_y_no_solapa():
    cfg = yaml.safe_load((ROOT / "config/asof_ampliado_v0.yaml").read_text())
    primaria = cfg["cohorte_primaria"]
    secundaria = cfg["cohorte_secundaria"]
    descriptivo = cfg["descriptivo"]
    assert len(primaria) == 6
    assert len(secundaria) == 3
    assert not set(primaria) & set(secundaria)
    assert set(descriptivo) == {"reloncavi_2019_prealerta"}
    assert set(primaria) | set(secundaria) | set(descriptivo) == set(cfg["events"])
    assert {cfg["events"][e]["date"] for e in primaria} >= {"2019-03-14", "2020-04-02"}
    assert cfg["lead_window_days"] == [7, 14]
    assert cfg["criterio_replicacion"]["eventos_alertados_min"] == 2
    assert cfg["latency_days"]["chl_4km"] == 8


def test_eventos_de_interes_estan_en_el_catalogo_revisado():
    cat = yaml.safe_load((ROOT / "reports/eventos/event_catalog.yaml").read_text())
    ids = {e["event_id"] for e in cat["events"]}
    cfg = yaml.safe_load((ROOT / "config/asof_ampliado_v0.yaml").read_text())
    assert set(cfg["events"]) <= ids
    assert all(e["revision_humana"] for e in cat["events"])
