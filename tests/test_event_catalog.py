"""Tests del catálogo de eventos y su auditoría de citas (S5)."""

from __future__ import annotations

from pathlib import Path

import yaml

from fan_risk.events.schema import EventRecord, normalizar_texto, validar_citas

ROOT = Path(__file__).resolve().parents[1]
CORPUS_PATH = ROOT / "reports" / "eventos" / "corpus.yaml"
CATALOG_PATH = ROOT / "reports" / "eventos" / "event_catalog.yaml"
CATALOGO_INICIAL = {"reloncavi_2016", "comau_2021", "magallanes_2026"}
CATALOGO_AMPLIADO = {
    "chiloe_pilpilehue_2019",
    "reloncavi_2019_prealerta",
    "quellon_tepun_2020",
    "aysen_2022",
    "reloncavi_2023",
    "hornopiren_2024",
    "aysen_2024",
}


def _cargar(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _fragmentos() -> dict[str, str]:
    return {str(f["fragment_id"]): str(f["texto"]) for f in _cargar(CORPUS_PATH)["fragments"]}


def test_corpus_tiene_al_menos_20_fragmentos_y_fuentes_primarias():
    data = _cargar(CORPUS_PATH)
    fragmentos = data["fragments"]
    assert len(fragmentos) >= 20
    ids = [f["fragment_id"] for f in fragmentos]
    assert len(ids) == len(set(ids))
    assert all(len(f["texto"]) >= 40 for f in fragmentos)
    assert all(str(f["url"]).startswith("http") for f in fragmentos)


def test_catalogo_completo_y_sin_campos_sin_cita():
    data = _cargar(CATALOG_PATH)
    registros = [EventRecord.model_validate(e) for e in data["events"]]
    assert {r.event_id for r in registros} == CATALOGO_INICIAL | CATALOGO_AMPLIADO
    fragmentos = _fragmentos()
    for registro in registros:
        assert validar_citas(registro, fragmentos) == []
        assert registro.citas  # todos los eventos tienen evidencia
        assert registro.fuente_url
    assert all(r.revision_humana for r in registros)  # las 10 fichas revisadas el 16-dic-2026


def test_cita_fuera_de_fragmento_se_detecta():
    record = EventRecord(
        event_id="x",
        taxon="taxón inventado",
        citas={"taxon": {"fragment_id": "F01", "cita": "taxón inventado"}},
    )
    errores = validar_citas(record, {"F01": "un texto que no contiene la frase"})
    assert errores


def test_cita_normaliza_saltos_de_linea():
    assert normalizar_texto("a\n  b\tc") == "a b c"
