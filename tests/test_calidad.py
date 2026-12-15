"""Tests de los chequeos de calidad S2 (E2.5)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from fan_risk.ingest.calidad import resumen_calidad, validar_tabla_chl


def _base() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "time": pd.to_datetime(["2021-04-01"] * 4),
            "latitude": [-42.5, -42.5, -42.5, -42.5],
            "longitude": [-72.5, -72.5, -72.5, -72.5],
            "chl": [1.0, float("nan"), float("nan"), 3.0],
            "chl_uncertainty": [10.0, float("nan"), float("nan"), 20.0],
            "flags": [0, 1, 1, 2],
            "dataset_id": ["ds"] * 4,
            "version": ["202211"] * 4,
            "downloaded_at": ["2026-12-14T21:00:00+00:00"] * 4,
        }
    )


def test_tabla_valida_y_resumen():
    res = resumen_calidad(_base())
    assert res["n_total"] == 4
    assert res["n_valid"] == 2
    assert res["coverage_frac"] == pytest.approx(0.5)
    assert res["land_frac"] == pytest.approx(0.5)
    assert res["coverage_water_frac"] == pytest.approx(1.0)
    assert res["n_interpolated"] == 1


def test_falla_columna_faltante():
    df = _base().drop(columns=["flags"])
    with pytest.raises(ValueError, match="faltan columnas"):
        validar_tabla_chl(df)


def test_falla_nulo_en_coordenadas():
    df = _base()
    df.loc[0, "latitude"] = float("nan")
    with pytest.raises(ValueError, match="latitude"):
        validar_tabla_chl(df)


def test_falla_chl_en_tierra():
    df = _base()
    df.loc[0, "flags"] = 1
    df.loc[0, "chl"] = 5.0
    with pytest.raises(ValueError, match="tierra"):
        validar_tabla_chl(df)


def test_falla_chl_infinito_o_fuera_de_rango():
    df = _base()
    df.loc[0, "chl"] = float("inf")
    with pytest.raises(ValueError, match="infinitos"):
        validar_tabla_chl(df)
    df.loc[0, "chl"] = 1001.0
    with pytest.raises(ValueError, match="fuera de"):
        validar_tabla_chl(df)


def test_falla_flags_fuera_de_rango():
    df = _base()
    df.loc[0, "flags"] = 4
    with pytest.raises(ValueError, match="flags"):
        validar_tabla_chl(df)


def test_falla_centro_multiple():
    df = _base()
    df["centro"] = ["100124", "100124", "100125", "100124"]
    with pytest.raises(ValueError, match="centro"):
        validar_tabla_chl(df, tiene_centro=True)


def test_tabla_vacia():
    df = _base().iloc[0:0]
    with pytest.raises(ValueError, match="vacía"):
        validar_tabla_chl(df)


def test_particiones_ingeridas_si_existen():
    raices = [
        Path("data/processed/chl_4km"),
        Path("data/processed/chl_300m"),
        Path("data/processed/chl_nrt_4km"),
    ]
    archivos = [p for r in raices if r.exists() for p in r.rglob("*.parquet")]
    if not archivos:
        pytest.skip("no hay particiones ingeridas en data/processed")
    for archivo in archivos:
        df = pd.read_parquet(archivo)
        tiene_centro = "centro" in df.columns
        res = validar_tabla_chl(df, tiene_centro=tiene_centro)
        assert res["n_total"] > 0
