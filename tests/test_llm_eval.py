"""Tests no-network del golden set y esquema de extracción LLM (S5)."""

from __future__ import annotations

from pathlib import Path

import yaml

from fan_risk.llm.client import parsear_json
from fan_risk.llm.schema import FIELDS, ExtraccionFragmento, validar_extraccion

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "reports" / "eventos" / "golden_set.yaml"
CORPUS = ROOT / "reports" / "eventos" / "corpus.yaml"


def _yaml(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def test_golden_set_20_fragmentos_y_campos_completos():
    golden = _yaml(GOLDEN)
    corpus_ids = {f["fragment_id"] for f in _yaml(CORPUS)["fragments"]}
    assert len(golden["fragments"]) == 20
    assert tuple(golden["fields"]) == FIELDS
    assert len({f["fragment_id"] for f in golden["fragments"]}) == 20
    for item in golden["fragments"]:
        assert item["fragment_id"] in corpus_ids
        assert set(item["expected"]) == set(FIELDS)


def test_extraccion_exige_cita_literal_y_fecha_iso():
    extraccion = ExtraccionFragmento(
        taxon={"valor": "Heterosigma akashiwo", "cita": "Heterosigma akashiwo"},
        fecha_inicio={"valor": "2021-03-27", "cita": "27 de marzo"},
    )
    errores = validar_extraccion(
        extraccion, "La microalga Heterosigma akashiwo apareció el 27 de marzo."
    )
    assert errores == []
    mala = ExtraccionFragmento(
        fecha_inicio={"valor": "27/03/2021", "cita": "27 de marzo"},
    )
    assert validar_extraccion(mala, "La fecha fue 27 de marzo.")


def test_parsear_json_tolera_cercas_markdown():
    assert parsear_json('```json\n{"ok": true}\n```') == {"ok": True}
