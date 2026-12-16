#!/usr/bin/env python
"""Valida el corpus/catálogo de eventos S5 y escribe el Parquet (E5.1–E5.4).

El catálogo está curado a partir de fragmentos textuales de fuentes primarias;
no se ejecutó extracción con LLM porque la clave de Gemini no está configurada.
La validación exige una cita localizable en el corpus para cada campo con valor.

Uso::

    PYTHONPATH=src .venv/bin/python scripts/build_event_catalog.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
import yaml

from fan_risk.events.schema import EventRecord, validar_citas


def _cargar_yaml(path: str) -> dict:
    with Path(path).open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: se esperaba un mapeo YAML")
    return data


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", default="reports/eventos/corpus.yaml")
    parser.add_argument("--catalog", default="reports/eventos/event_catalog.yaml")
    parser.add_argument("--out", default="data/processed/event_catalog.parquet")
    args = parser.parse_args(argv[1:])

    corpus = _cargar_yaml(args.corpus)
    fragments = corpus.get("fragments", [])
    ids = [str(f["fragment_id"]) for f in fragments]
    if len(ids) != len(set(ids)):
        raise ValueError("fragment_id duplicado en el corpus")
    if len(fragments) < 20:
        raise ValueError(f"corpus insuficiente: {len(fragments)} fragmentos (<20)")
    textos = {str(f["fragment_id"]): str(f["texto"]) for f in fragments}

    catalog = _cargar_yaml(args.catalog)
    records = [EventRecord.model_validate(item) for item in catalog.get("events", [])]
    if not records:
        raise ValueError("catálogo sin eventos")
    errores: list[str] = []
    for record in records:
        errores.extend(validar_citas(record, textos))
    if errores:
        raise ValueError("catálogo inválido:\n" + "\n".join(errores))

    filas: list[dict] = []
    for record in records:
        d = record.model_dump(mode="json")
        citas = d.pop("citas")
        d["citas_json"] = json.dumps(citas, ensure_ascii=False)
        d["acs_json"] = json.dumps(d.pop("acs"), ensure_ascii=False)
        d["centros_json"] = json.dumps(d.pop("centros"), ensure_ascii=False)
        d["fuente_url_json"] = json.dumps(d.pop("fuente_url"), ensure_ascii=False)
        d["fragment_ids"] = ",".join(sorted({cita["fragment_id"] for cita in citas.values()}))
        filas.append(d)
    frame = pd.DataFrame(filas)
    destino = Path(args.out)
    destino.parent.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(destino, index=False)
    print(
        f"catálogo: {len(records)} eventos, {len(fragments)} fragmentos, "
        f"citas validadas -> {destino}",
        flush=True,
    )
    if any(not r.revision_humana for r in records):
        print(
            "AVISO: catálogo en BORRADOR; revision_humana=false en al menos un evento.",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
