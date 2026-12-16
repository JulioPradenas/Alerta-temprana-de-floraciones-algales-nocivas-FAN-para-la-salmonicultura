"""Auditoría de etiquetas in-situ/oficiales contra el corpus."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from fan_risk.events.schema import normalizar_texto

ROOT = Path(__file__).resolve().parents[1]


def test_citas_insitu_aparecen_en_el_corpus():
    corpus = yaml.safe_load((ROOT / "reports/eventos/corpus.yaml").read_text(encoding="utf-8"))
    textos = {str(f["fragment_id"]): str(f["texto"]) for f in corpus["fragments"]}
    labels = pd.read_csv(ROOT / "reports/eventos/insitu_labels.csv")
    assert not labels.empty
    for row in labels.itertuples(index=False):
        assert normalizar_texto(row.cita) in normalizar_texto(textos[str(row.fragment_id)])
