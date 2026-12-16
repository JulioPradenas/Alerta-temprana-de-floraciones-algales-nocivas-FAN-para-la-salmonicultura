"""Tests de extracción de física GLORYS/PHY (E3.2)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from fan_risk.features.physical import (
    add_stratification_z,
    eos80_density,
    nearest_valid_pixel,
    physical_profile_site_day,
    physical_site_day_from_frame,
)


def test_elige_el_pixel_valido_mas_cercano():
    lat = np.array([0.0, 0.1, 0.2])
    lon = np.array([0.0, 0.0, 0.0])
    val = np.array([np.nan, 1.0, 2.0])
    tlat, tlon, dist = nearest_valid_pixel(lat, lon, val, lat=0.0, lon=0.0)
    assert tlat == 0.1
    assert tlon == 0.0
    assert dist == pytest.approx(0.1)


def test_fuera_de_radio_devuelve_nan_pero_reporta_distancia():
    tlat, tlon, dist = nearest_valid_pixel(
        np.array([0.0]), np.array([0.0]), np.array([1.0]), lat=1.0, lon=0.0, max_distance_deg=0.5
    )
    assert np.isnan(tlat) and np.isnan(tlon)
    assert dist == pytest.approx(1.0)


def test_sin_pixel_valido_devuelve_todo_nan():
    tlat, tlon, dist = nearest_valid_pixel(
        np.array([0.0]), np.array([0.0]), np.array([np.nan]), lat=0.0, lon=0.0
    )
    assert np.isnan(tlat) and np.isnan(tlon) and np.isnan(dist)


def test_serie_sitio_dia_extrae_pixel_y_no_imputa_fuera_de_radio():
    fechas = pd.to_datetime(["2021-04-01", "2021-04-02"])
    filas = []
    for fecha in fechas:
        filas.extend(
            [
                {
                    "time": fecha,
                    "latitude": 0.0,
                    "longitude": 0.0,
                    "thetao": 10.0,
                    "so": 33.0,
                    "uo": 0.1,
                    "vo": 0.2,
                    "mlotst": 20.0,
                },
                {
                    "time": fecha,
                    "latitude": 1.0,
                    "longitude": 1.0,
                    "thetao": np.nan,
                    "so": np.nan,
                    "uo": np.nan,
                    "vo": np.nan,
                    "mlotst": np.nan,
                },
            ]
        )
    frame = pd.DataFrame(filas)
    sites = pd.DataFrame({"site_key": ["A", "B"], "lat": [0.0, 1.0], "lon": [0.0, 1.0]})
    out = physical_site_day_from_frame(frame, sites, max_distance_deg=0.5)
    a = out[out["site_key"] == "A"]
    b = out[out["site_key"] == "B"]
    assert len(a) == 2
    assert a["sst"].tolist() == [10.0, 10.0]
    assert a["current_speed"].iloc[0] == pytest.approx(np.hypot(0.1, 0.2))
    assert len(b) == 2
    assert b["available"].tolist() == [False, False]
    assert b["sst"].isna().all()


def test_eos80_densidad_agua_estandar_y_orden_termico():
    # Agua tipo océano: más fría y salada => más densa; valores ~1025 kg/m³.
    rho_fria = eos80_density(10.0, 35.0)
    rho_calida = eos80_density(15.0, 35.0)
    assert 1024.0 < float(rho_fria) < 1028.0
    assert rho_fria > rho_calida
    assert eos80_density(np.nan, 35.0) != eos80_density(10.0, 35.0)  # NaN propaga
    assert np.isnan(eos80_density(np.nan, 35.0))


def _perfil_fixture():
    filas = []
    for fecha in pd.to_datetime(["2021-04-01", "2021-04-02"]):
        filas.append(
            {
                "time": fecha,
                "latitude": 0.0,
                "longitude": 0.0,
                "thetao": 12.0,
                "so": 34.0,
                "uo": 0.1,
                "vo": 0.0,
                "mlotst": 20.0,
            }
        )
    surf = pd.DataFrame(filas)
    prof = surf.copy()
    prof["thetao"] = [10.0, 9.0]
    prof["so"] = [34.2, 34.3]
    sites = pd.DataFrame({"site_key": ["A"], "lat": [0.0], "lon": [0.0]})
    return surf, prof, sites


def test_perfil_20m_calcula_dt_y_drho_potencial():
    surf, prof, sites = _perfil_fixture()
    out = physical_profile_site_day(surf, prof, sites)
    assert out["thetao_20m"].tolist() == [10.0, 9.0]
    assert out["so_20m"].tolist() == [34.2, 34.3]
    assert out["stratification_dt"].tolist() == pytest.approx([2.0, 3.0])
    esperado = eos80_density(10.0, 34.2) - eos80_density(12.0, 34.0)
    assert out["stratification_drho"].iloc[0] == pytest.approx(esperado)
    assert out["stratification_available"].all()


def test_perfil_20m_sin_capa_profunda_no_imputa():
    surf, prof, sites = _perfil_fixture()
    prof.loc[:, "thetao"] = np.nan
    out = physical_profile_site_day(surf, prof, sites)
    assert out["thetao_20m"].isna().all()
    assert out["stratification_dt"].isna().all()
    assert not out["stratification_available"].any()
    # La superficie sigue disponible.
    assert out["sst"].tolist() == [12.0, 12.0]


def _serie_estratificacion(anios: int = 4) -> pd.DataFrame:
    fechas = pd.date_range("2016-01-01", periods=365 * anios, freq="D")
    filas = pd.DataFrame({"site_key": "A", "date": fechas})
    filas["stratification_drho"] = 0.5 + 0.1 * np.sin(np.arange(len(filas)) / 30.0)
    evento = filas["date"].dt.strftime("%Y-%m").eq("2019-04")
    filas.loc[evento, "stratification_drho"] = 2.5
    return filas


def test_add_stratification_z_detecta_evento_por_dia_del_anio():
    df = _serie_estratificacion()
    out = add_stratification_z(df)
    assert "stratification_z" in out.columns
    # No arrastra columnas internas de la climatología.
    assert not {"center", "scale", "p90", "n_obs"} & set(out.columns)
    evento = out[out["date"].dt.strftime("%Y-%m").eq("2019-04")]["stratification_z"]
    assert evento.median() > 10
    base = out[~out["date"].dt.strftime("%Y-%m").eq("2019-04")]["stratification_z"]
    assert base.notna().all()
    assert (base.abs() < 5).mean() > 0.9


def test_add_stratification_z_no_imputa_sin_valor_ni_sin_base():
    df = _serie_estratificacion()
    out = add_stratification_z(df)
    fila = out.iloc[[0]].copy()
    fila["stratification_drho"] = np.nan
    assert np.isnan(add_stratification_z(fila)["stratification_z"].iloc[0])

    # Un año sin historia suficiente por DOY deja z en NaN, no en 0.
    un_anio = _serie_estratificacion(anios=1)
    z = add_stratification_z(un_anio, min_obs=10)["stratification_z"]
    assert z.isna().all()
