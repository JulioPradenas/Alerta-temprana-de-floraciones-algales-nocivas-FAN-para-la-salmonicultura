"""Tests de extracción ERA5 por sitio y features atmosféricas (E3.2)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from fan_risk.features.era5 import (
    ERA5_SECONDS_DAY,
    add_era5_anomalies,
    add_precip_accumulation,
    era5_site_day_from_frame,
    era5_weekly_features,
    nearest_grid_point,
)
from fan_risk.ingest.era5_openmeteo import daily_from_hourly, era5_grid


def test_celda_mas_cercana_corrige_longitud_por_cos_lat():
    # A -42°S, 1° de longitud equivale a ~0,74° de gran círculo.
    lat = np.array([-42.0, -42.0])
    lon = np.array([-72.0, -72.25])
    tlat, tlon, dist = nearest_grid_point(lat, lon, lat=-42.0, lon=-72.2)
    assert (tlat, tlon) == (-42.0, -72.25)
    assert dist == pytest.approx(0.05 * np.cos(np.deg2rad(42.0)))


def test_sitio_extrae_celda_y_calcula_viento():
    lat = np.array([-42.0, -42.0, -55.0])
    lon = np.array([-72.0, -72.25, -72.25])
    frame = pd.DataFrame(
        {
            "time": pd.to_datetime(["2021-04-01", "2021-04-01", "2021-04-01"]),
            "latitude": lat,
            "longitude": lon,
            "u10": [3.0, 9.0, 1.0],
            "v10": [4.0, 9.0, 1.0],
            "t2m": [280.0, 281.0, 275.0],
            "ssrd": [1.7e7, 1.8e7, 1.0e7],
            "tp": [0.001, 0.002, 0.0],
        }
    )
    sites = pd.DataFrame({"site_key": ["A"], "lat": [-42.05], "lon": [-72.05]})
    out = era5_site_day_from_frame(frame, sites)
    assert len(out) == 1
    assert out["wind"].iloc[0] == pytest.approx(5.0)
    assert out["available"].iloc[0] == True  # noqa: E712
    assert out["era5_distance_deg"].iloc[0] < 0.1
    assert out["ssrd"].iloc[0] == pytest.approx(1.7e7)


def test_sitio_con_dato_nan_no_se_marca_disponible():
    frame = pd.DataFrame(
        {
            "time": pd.to_datetime(["2021-04-01"]),
            "latitude": [-42.0],
            "longitude": [-72.0],
            "u10": [np.nan],
            "v10": [4.0],
            "t2m": [280.0],
            "ssrd": [1.7e7],
            "tp": [0.001],
        }
    )
    sites = pd.DataFrame({"site_key": ["A"], "lat": [-42.05], "lon": [-72.05]})
    out = era5_site_day_from_frame(frame, sites)
    assert out["available"].tolist() == [False]
    assert out["wind"].isna().all()


def test_sitio_fuera_de_radio_queda_sin_era5():
    frame = pd.DataFrame(
        {
            "time": pd.to_datetime(["2021-04-01"]),
            "latitude": [-42.0],
            "longitude": [-72.0],
            "u10": [3.0],
            "v10": [4.0],
            "t2m": [280.0],
            "ssrd": [1.7e7],
            "tp": [0.001],
        }
    )
    sites = pd.DataFrame({"site_key": ["B"], "lat": [-51.6], "lon": [-72.6]})
    out = era5_site_day_from_frame(frame, sites, max_distance_deg=0.5)
    assert out["available"].tolist() == [False]
    assert out["wind"].isna().all()
    assert out["era5_distance_deg"].iloc[0] > 0.5


def test_tp7d_suma_movil_solo_con_7_dias():
    fechas = pd.date_range("2021-04-01", periods=9, freq="D")
    daily = pd.DataFrame(
        {"site_key": "A", "date": fechas, "tp": 0.001, "wind": 2.0, "ssrd": 1.0, "t2m": 280.0}
    )
    out = add_precip_accumulation(daily)
    assert np.isnan(out["tp7d"].iloc[5])
    assert out["tp7d"].iloc[6] == pytest.approx(0.007)
    assert out["tp7d"].iloc[8] == pytest.approx(0.007)


def test_semana_era5_convierte_radiacion_y_suma_lluvia():
    fechas = pd.date_range("2021-04-05", periods=7, freq="D")  # lunes a domingo
    daily = pd.DataFrame(
        {
            "site_key": "A",
            "date": fechas,
            "wind": [1.0, 2.0, 3.0, 4.0, 3.0, 2.0, 1.0],
            "ssrd": [ERA5_SECONDS_DAY * 100.0] * 7,
            "tp": [0.001] * 7,
            "t2m": [280.0] * 7,
            "available": [True] * 7,
        }
    )
    out = era5_weekly_features(daily)
    assert len(out) == 1
    assert out["week_start"].iloc[0] == pd.Timestamp("2021-04-05")
    assert out["wind"].iloc[0] == pytest.approx(2.0)
    assert out["ssrd"].iloc[0] == pytest.approx(100.0)
    assert out["tp7d"].iloc[0] == pytest.approx(0.007)
    assert out["era5_n_days"].iloc[0] == 7


def test_tp7d_no_puentea_hueco_de_fechas():
    fechas = [pd.Timestamp("2021-04-01") + pd.Timedelta(days=d) for d in (0, 1, 2, 4, 5, 6, 7, 8)]
    daily = pd.DataFrame(
        {"site_key": "A", "date": fechas, "tp": 0.01, "wind": 1.0, "ssrd": 1.0, "t2m": 280.0}
    )
    out = add_precip_accumulation(daily)
    fila_8 = out[out["date"] == pd.Timestamp("2021-04-08")]["tp7d"].iloc[0]
    assert np.isnan(fila_8) or fila_8 < 0.07


def _serie_atmosferica(anios: int = 4) -> pd.DataFrame:
    fechas = pd.date_range("2017-01-01", periods=365 * anios, freq="D")
    doy = fechas.day_of_year
    rng = np.random.default_rng(3)
    df = pd.DataFrame({"site_key": "A", "date": fechas})
    df["wind"] = 4.0 + 1.5 * np.cos(2 * np.pi * doy / 365) + rng.normal(0, 0.2, len(df))
    df["ssrd"] = 1.6e7 + 5e6 * np.sin(2 * np.pi * doy / 365) + rng.normal(0, 2e5, len(df))
    df["tp7d"] = 0.02 + rng.normal(0, 0.002, len(df))
    df["tp"] = 0.003
    df["t2m"] = 280.0
    df["available"] = True
    return df


def test_anomalias_era5_detectan_episodio_calma_y_sequia():
    df = _serie_atmosferica(anios=4)
    abril = df["date"].dt.strftime("%Y-%m").eq("2019-04") & (df["date"].dt.day.between(8, 14))
    df.loc[abril, "wind"] = 0.8
    df.loc[abril, "tp7d"] = 0.0
    out = add_era5_anomalies(df)
    assert {"wind_z", "ssrd_z", "tp7d_z"} <= set(out.columns)
    assert out.loc[abril, "wind_z"].median() < -1
    assert out.loc[abril, "tp7d_z"].median() < -1
    assert out["ssrd_z"].notna().any()


def _horario_openmeteo(dias: int = 2) -> pd.DataFrame:
    time = pd.date_range("2021-04-01", periods=24 * dias, freq="h")
    return pd.DataFrame(
        {
            "time": time,
            "temperature_2m": 10.0,
            "wind_speed_10m": 5.0,
            "wind_direction_10m": 270.0,  # desde el oeste: u=+5, v=0
            "shortwave_radiation": 100.0,
            "precipitation": 1.0,
        }
    )


def test_openmeteo_agrega_horario_a_diario_con_unidades_era5():
    out = daily_from_hourly(_horario_openmeteo(dias=2))
    assert len(out) == 2
    assert out["time"].tolist() == [pd.Timestamp("2021-04-01"), pd.Timestamp("2021-04-02")]
    assert out["u10"].tolist() == pytest.approx([5.0, 5.0])
    assert out["v10"].tolist() == pytest.approx([0.0, 0.0])
    assert out["t2m"].iloc[0] == pytest.approx(283.15)
    # 100 W/m² × 24 h × 3600 s
    assert out["ssrd"].iloc[0] == pytest.approx(8_640_000.0)
    # 1 mm/h × 24 h = 24 mm = 0,024 m
    assert out["tp"].iloc[0] == pytest.approx(0.024)


def test_openmeteo_dia_incompleto_queda_nan_y_no_se_imputa():
    horario = _horario_openmeteo(dias=2).drop(index=5)
    out = daily_from_hourly(horario)
    assert out["u10"].isna().iloc[0] and out["tp"].isna().iloc[0]
    assert out["ssrd"].isna().iloc[0]
    assert out["u10"].iloc[1] == pytest.approx(5.0)


def test_openmeteo_rejilla_coincide_con_recorte_era5():
    lats, lons = era5_grid()
    assert len(lats) == 65 and len(lons) == 49
    assert lats[0] == -56.0 and lats[-1] == -40.0
    assert lons[0] == -78.0 and lons[-1] == -66.0
