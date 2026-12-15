"""Tests de extracción de física GLORYS/PHY (E3.2)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from fan_risk.features.physical import nearest_valid_pixel, physical_site_day_from_frame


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
