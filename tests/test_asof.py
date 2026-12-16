"""Tests de features as-of y no fuga temporal (S4, ADR-04)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from fan_risk.eval.asof import (
    asof_chl_4km_weekly,
    asof_era5_weekly,
    asof_physical_weekly,
    weekly_issue_dates,
)


def _fechas(anios: int = 4) -> pd.DatetimeIndex:
    return pd.date_range("2016-01-01", periods=365 * anios, freq="D")


def _chl_diario(anios: int = 4) -> pd.DataFrame:
    fechas = _fechas(anios)
    doy = fechas.day_of_year
    rng = np.random.default_rng(1)
    log_chl = np.log10(2.0 + 0.3 * np.sin(2 * np.pi * doy / 365) + rng.normal(0, 0.03, len(fechas)))
    return pd.DataFrame(
        {
            "site_key": "A",
            "date": fechas,
            "log_chl": log_chl,
            "chl_median": 10**log_chl,
            "coverage_frac": 0.6,
            "land_frac": 0.1,
            "n_valid_pixels": 10,
        }
    )


def _era5_diario(anios: int = 4) -> pd.DataFrame:
    fechas = _fechas(anios)
    doy = fechas.day_of_year
    tp = np.full(len(fechas), 0.002)
    tp7d = pd.Series(tp).rolling(7, min_periods=1).sum().to_numpy()
    return pd.DataFrame(
        {
            "site_key": "A",
            "date": fechas,
            "wind": 3.0 + np.sin(2 * np.pi * doy / 365),
            "ssrd": 1.2e7 + 2e6 * np.sin(2 * np.pi * doy / 365),
            "tp": tp,
            "tp7d": tp7d,
            "t2m": 280.0,
            "available": True,
            "era5_distance_deg": 0.05,
        }
    )


def _physical_diario(anios: int = 4) -> pd.DataFrame:
    fechas = _fechas(anios)
    doy = fechas.day_of_year
    return pd.DataFrame(
        {
            "site_key": "A",
            "date": fechas,
            "stratification_drho": 0.6 + 0.05 * np.sin(2 * np.pi * doy / 365),
            "stratification_available": True,
            "physics_distance_20m_deg": 0.05,
        }
    )


def test_emisiones_semanales_caen_en_lunes():
    issues = weekly_issue_dates("2017-01-03", "2017-01-31")
    assert list(issues) == list(
        pd.to_datetime(["2017-01-09", "2017-01-16", "2017-01-23", "2017-01-30"])
    )


def test_chl_asof_etiqueta_corte_y_no_usa_datos_futuros():
    issues = weekly_issue_dates("2017-01-02", "2018-12-31")
    base = asof_chl_4km_weekly(_chl_diario(), issues)
    issue = pd.Timestamp("2018-06-04")
    fila = base.loc[base["week_start"].eq(issue)].iloc[0]
    assert fila["cutoff_chl_4km"] == issue - pd.Timedelta(days=8)
    assert fila["n_days"] == 7

    alterado = _chl_diario()
    futuro = alterado["date"] > issue - pd.Timedelta(days=8)
    alterado.loc[futuro, "log_chl"] += 5.0
    alterado.loc[futuro, "coverage_frac"] = 0.0
    alt = asof_chl_4km_weekly(alterado, issues)
    fila_alt = alt.loc[alt["week_start"].eq(issue)].iloc[0]
    assert np.isclose(fila["z_chl"], fila_alt["z_chl"], equal_nan=True)
    assert np.isclose(fila["coverage_frac"], fila_alt["coverage_frac"], equal_nan=True)


def test_era5_asof_no_usa_datos_futuros():
    issues = weekly_issue_dates("2017-01-02", "2018-12-31")
    base = asof_era5_weekly(_era5_diario(), issues)
    issue = pd.Timestamp("2018-06-04")
    fila = base.loc[base["week_start"].eq(issue)].iloc[0]
    assert fila["cutoff_era5"] == issue - pd.Timedelta(days=5)
    assert np.isfinite(fila["wind_z"])

    alterado = _era5_diario()
    alterado.loc[alterado["date"] > issue - pd.Timedelta(days=5), "wind"] *= 10.0
    alt = asof_era5_weekly(alterado, issues)
    fila_alt = alt.loc[alt["week_start"].eq(issue)].iloc[0]
    assert np.isclose(fila["wind_z"], fila_alt["wind_z"], equal_nan=True)
    assert np.isclose(fila["ssrd_z"], fila_alt["ssrd_z"], equal_nan=True)


def test_fisica_asof_no_usa_datos_futuros():
    issues = weekly_issue_dates("2017-01-02", "2018-12-31")
    base = asof_physical_weekly(_physical_diario(), issues)
    issue = pd.Timestamp("2018-06-04")
    fila = base.loc[base["week_start"].eq(issue)].iloc[0]
    assert fila["cutoff_physical"] == issue - pd.Timedelta(days=60)
    assert np.isfinite(fila["stratification_z"])

    alterado = _physical_diario()
    alterado.loc[alterado["date"] > issue - pd.Timedelta(days=60), "stratification_drho"] *= 10.0
    alt = asof_physical_weekly(alterado, issues)
    fila_alt = alt.loc[alt["week_start"].eq(issue)].iloc[0]
    assert np.isclose(fila["stratification_z"], fila_alt["stratification_z"], equal_nan=True)


def test_asof_chl_primer_ano_sin_linea_base_es_nan():
    issues = weekly_issue_dates("2017-01-02", "2017-01-09")
    out = asof_chl_4km_weekly(_chl_diario(), issues)
    # 2017-01-02 usa la semana que termina 2016-12-25; 2016 no tiene base previa.
    primero = out.loc[out["week_start"].eq(pd.Timestamp("2017-01-02"))]
    assert primero["z_chl"].isna().all()


def test_chl_asof_con_historia_previa_hace_evaluable_2016():
    fechas = pd.date_range("2011-01-01", periods=365 * 6, freq="D")
    doy = fechas.day_of_year
    rng = np.random.default_rng(2)
    log_chl = np.log10(2.0 + 0.3 * np.sin(2 * np.pi * doy / 365) + rng.normal(0, 0.03, len(fechas)))
    daily = pd.DataFrame(
        {
            "site_key": "A",
            "date": fechas,
            "log_chl": log_chl,
            "chl_median": 10**log_chl,
            "coverage_frac": 0.6,
            "land_frac": 0.1,
            "n_valid_pixels": 10,
        }
    )
    issues = weekly_issue_dates("2016-01-04", "2016-12-31")
    out = asof_chl_4km_weekly(daily, issues)
    fila = out.loc[out["week_start"].eq(pd.Timestamp("2016-04-04"))].iloc[0]
    assert np.isfinite(fila["z_chl"])
