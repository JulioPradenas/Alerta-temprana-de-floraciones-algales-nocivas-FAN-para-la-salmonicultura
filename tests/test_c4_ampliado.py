"""Tests del C4 ampliado: ACS nuevas de los eventos revisados."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from fan_risk.ingest.sitios import EVENTOS_C4_AMPLIADO, cargar_sitios, validar_catalogo

C4 = Path("reports/spike/C4_sites_ampliado.csv")
C4_ORIGINAL = Path("reports/spike/C4_sites.csv")

ESPERADO = {
    "chiloe_pilpilehue_2019": {"caso": 14, "control": 4, "control_acs": {"10A", "9A"}},
    "quellon_tepun_2020": {"caso": 23, "control": 4, "control_acs": {"12B", "11"}},
    "aysen_2022": {"caso": 41, "control": 4, "control_acs": {"28A", "31B"}},
    "hornopiren_2024": {"caso": 29, "control": 4, "control_acs": {"1", "8"}},
    "aysen_2024": {"caso": 8, "control": 4, "control_acs": {"21C", "22A"}},
}


@pytest.fixture(scope="module")
def sitios():
    return cargar_sitios(C4)


def test_minimo_y_conteos_del_c4_ampliado(sitios):
    resumen = validar_catalogo(sitios, eventos=EVENTOS_C4_AMPLIADO)
    assert set(resumen) == set(ESPERADO)
    for evento, esperado in ESPERADO.items():
        assert resumen[evento]["caso"] == esperado["caso"]
        assert resumen[evento]["control"] == esperado["control"]
    assert len(sitios) == 135
    assert sum(s.rol == "caso" for s in sitios) == 115
    assert sum(s.rol == "control" for s in sitios) == 20


def test_acs_de_casos_y_controles(sitios):
    afectadas = {
        "chiloe_pilpilehue_2019": {"10B"},
        "quellon_tepun_2020": {"12A"},
        "aysen_2022": {"31A", "30A", "30B"},
        "hornopiren_2024": {"17B"},
        "aysen_2024": {"22B"},
    }
    for evento, esperado in ESPERADO.items():
        caso = {s.acs for s in sitios if s.evento == evento and s.rol == "caso"}
        control = {s.acs for s in sitios if s.evento == evento and s.rol == "control"}
        assert caso == afectadas[evento]
        assert control == esperado["control_acs"]


def test_centros_unicos_y_sin_solape_con_el_c4_original(sitios):
    original = cargar_sitios(C4_ORIGINAL)
    assert len({s.centro for s in sitios}) == len(sitios)
    assert not ({s.centro for s in sitios} & {s.centro for s in original})
    assert not ({s.acs for s in sitios} & {s.acs for s in original})


def test_tepun_es_caso_nombrado(sitios):
    q = [s for s in sitios if s.evento == "quellon_tepun_2020" and s.rol == "caso"]
    assert any(s.centro == "102043" for s in q)


def test_fuentes_y_coordenadas(sitios):
    for s in sitios:
        assert s.fuente_evento and "sernapesca.cl" in s.fuente_evento
        assert s.fuente_centro_acs and s.fuente_ubicacion
        assert "subpesca" in s.fuente_ubicacion.lower()
        if s.rol == "control":
            assert s.fuente_control
        else:
            assert s.fuente_control == ""
        assert -56.0 <= s.lat <= -17.0
        assert -78.0 <= s.lon <= -66.0


def test_sin_centros_con_coordenada_no_se_inventan():
    d = pd.read_csv(C4)
    assert len(d["centro"].astype(str).unique()) == len(d)
    assert d["acs"].notna().all()
