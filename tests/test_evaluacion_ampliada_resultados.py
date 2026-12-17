"""Coherencia de las tablas versionadas de la evaluación ampliada."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/evaluacion_ampliada"


def test_manifiesto_apunta_al_protocolo_y_config_congelados():
    m = json.loads((OUT / "manifiesto.json").read_text())
    protocolo = ROOT / m["protocolo"]
    assert m["protocolo_sha256"] == hashlib.sha256(protocolo.read_bytes()).hexdigest()
    assert (
        m["config_sha256"]
        == hashlib.sha256((ROOT / "config/asof_ampliado_v0.yaml").read_bytes()).hexdigest()
    )
    assert m["features_filas"] == 89232
    assert m["sitios"] == 156


def test_eventos_primarios_evaluables_y_sin_alerta():
    ev = pd.read_csv(OUT / "eventos.csv")
    primaria = ev[ev["cohorte"] == "primaria"]
    assert len(primaria) == 6
    assert primaria["evaluable"].all()
    assert not primaria["alerta_en_ventana"].any()
    assert primaria["n_casos_evaluables"].sum() == 109
    assert (primaria["z_chl_max_casos_ventana"] < 2).all()
    assert set(ev["cohorte"]) == {"primaria", "secundaria", "descriptiva"}
    assert len(ev) == 10
    assert ev["alerta_en_ventana"].sum() == 0
    mag = ev.set_index("evento").loc["magallanes_2026"]
    assert bool(mag["alerta_previa_30d"]) and mag["lead_time_previo_30d_dias"] == 4


def test_sitios_de_los_eventos_reutilizados_no_quedaron_vacios():
    se = pd.read_csv(OUT / "sitios_evento.csv", dtype={"site_key": str})
    for evento in ("reloncavi_2023", "reloncavi_2019_prealerta"):
        filas = se[se["evento"] == evento]
        assert len(filas) == 5
        assert set(filas["rol"]) == {"caso", "control"}
    assert set(se["evento"]) >= {
        "chiloe_pilpilehue_2019",
        "quellon_tepun_2020",
        "aysen_2022",
        "hornopiren_2024",
        "aysen_2024",
    }


def test_numeros_de_carga_del_reporte():
    carga = pd.read_csv(OUT / "carga.csv")
    fila = carga[(carga["ambito"] == "C4_ampliado_156") & (carga["regla"] == "alerta")].iloc[0]
    assert int(fila["n_sitio_semana_evaluables"]) == 66622
    assert int(fila["n_sitio_semana_alerta"]) == 210
    original = carga[(carga["ambito"] == "C4_original_21") & (carga["regla"] == "alerta")].iloc[0]
    assert int(original["n_sitio_semana_evaluables"]) == 8372
    assert int(original["n_sitio_semana_alerta"]) == 91
    reglas = pd.read_csv(OUT / "reglas.csv").set_index(["regla", "cohorte"])
    assert reglas.loc[("indice_v0_alerta", "primaria"), "eventos_alertados"] == 0
