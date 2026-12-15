"""Tests del índice v0 explicable (E3.3)."""

from __future__ import annotations

import json

import pandas as pd

from fan_risk.index import add_risk_index, cargar_config


def _features(**overrides) -> pd.DataFrame:
    weeks = pd.date_range("2021-03-01", periods=4, freq="7D")
    df = pd.DataFrame(
        {
            "site_key": ["A"] * 4,
            "week_start": weeks,
            "z_chl": [0.1, 0.2, 1.2, 0.3],
            "coverage_frac": [0.5, 0.5, 0.5, 0.5],
        }
    )
    for col, values in overrides.items():
        df[col] = values
    return df


def test_config_incluye_pesos_y_umbrales():
    cfg = cargar_config()
    assert cfg["chl"]["alerta_persistence_weeks"] == 2
    total = sum(float(i["weight"]) for i in cfg["precursores"]["indicators"].values())
    assert total == 1.0


def test_anomalia_moderada_es_vigilancia():
    out = add_risk_index(_features())
    assert out.loc[out["week_start"].eq("2021-03-15"), "risk_level"].iloc[0] == "vigilancia"


def test_anomalia_fuerte_persistente_es_alerta():
    df = _features(z_chl=[0.1, 2.5, 2.5, 0.3])
    out = add_risk_index(df)
    alertas = out[out["risk_level"] == "alerta"]
    assert len(alertas) == 1
    assert alertas["week_start"].iloc[0] == pd.Timestamp("2021-03-15")
    assert alertas["persistencia_chl"].iloc[0] == 2


def test_una_semana_fuerte_no_es_alerta():
    df = _features(z_chl=[0.1, 2.5, 0.4, 0.3])
    out = add_risk_index(df)
    assert "alerta" not in set(out["risk_level"])
    assert out.loc[out["week_start"].eq("2021-03-08"), "risk_level"].iloc[0] == "vigilancia"


def test_cobertura_insuficiente_es_sin_dato_aunque_haya_senal():
    df = _features(z_chl=[0.1, 2.5, 2.5, 0.3], coverage_frac=[0.5, 0.05, 0.05, 0.5])
    out = add_risk_index(df)
    assert out.loc[out["week_start"].eq("2021-03-15"), "risk_level"].iloc[0] == "sin_dato"


def test_dos_precursores_fuertes_son_vigilancia():
    df = _features(
        z_chl=[0.1, 0.2, 0.3, 0.4],
        wind_z=[0.0, -2.0, -2.0, 0.0],
        ssrd_z=[0.0, 2.0, 2.0, 0.0],
    )
    out = add_risk_index(df)
    assert out.loc[out["week_start"].eq("2021-03-08"), "risk_level"].iloc[0] == "vigilancia"
    assert out.loc[out["week_start"].eq("2021-03-08"), "precursores_fuertes"].iloc[0] == 2
    assert out.loc[out["week_start"].eq("2021-03-08"), "score"].iloc[0] == 0.5


def test_explicacion_es_json_y_trae_contribuciones():
    df = _features(
        z_chl=[0.1, 2.5, 2.5, 0.3],
        wind_z=[0.0, -2.0, -2.0, 0.0],
    )
    out = add_risk_index(df)
    exp = json.loads(out.loc[out["risk_level"].eq("alerta"), "explicacion"].iloc[0])
    assert exp["version"] == "0.1.0"
    assert exp["nivel"] == "alerta"
    assert exp["persistencia_chl"] == 2
    var = {v["variable"]: v for v in exp["variables"]}
    assert var["wind_z"]["indicador"] is True
    assert var["wind_z"]["contribucion"] == 0.25
    assert var["ssrd_z"]["disponible"] is False


def test_sin_senal_es_normal():
    df = _features()
    df["z_chl"] = [0.1, 0.2, 0.3, 0.4]
    out = add_risk_index(df)
    assert set(out["risk_level"]) == {"normal"}
