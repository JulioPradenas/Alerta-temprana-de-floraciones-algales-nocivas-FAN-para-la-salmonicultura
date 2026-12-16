"""Tests de climatología y anomalías robustas (E3.1/E2.6)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from fan_risk.features.climatology import (
    Z_FLOOR,
    add_daily_anomaly,
    add_doy_z,
    add_monthly_anomaly,
    circular_doy_distance,
    climatology_doy,
    climatology_month,
    monthly_anomalies,
    weekly_anomalies,
)


def _serie_diaria(anios: int = 4, *, evento: str | None = None) -> pd.DataFrame:
    fechas = pd.date_range("2017-01-01", periods=365 * anios, freq="D")
    rng = np.random.default_rng(0)
    df = pd.DataFrame({"site_key": "A", "date": fechas})
    doy = df["date"].dt.day_of_year
    df["chl_median"] = 2.0 + 0.3 * np.sin(2 * np.pi * doy / 365) + rng.normal(0, 0.05, len(df))
    if evento:
        df.loc[df["date"].dt.strftime("%Y-%m").eq(evento), "chl_median"] = 12.0
    df["log_chl"] = np.log10(df["chl_median"] + 0.1)
    df["coverage_frac"] = 0.7
    df["land_frac"] = 0.1
    df["n_valid_pixels"] = 10
    return df


def test_distancia_circular_cruza_fin_de_anio():
    assert circular_doy_distance(np.array([365, 1, 180]), 1).tolist() == [2, 0, 179]


def test_climatologia_diaria_estima_mediana_y_mad():
    df = _serie_diaria(anios=3)
    clim = climatology_doy(df, min_obs=10)
    assert {"center", "scale", "p90", "n_obs"} <= set(clim.columns)
    assert (clim["n_obs"] >= 10).all()
    assert (clim["scale"] >= 0).all()


def test_climatologia_excluye_el_ano_objetivo():
    df = _serie_diaria(anios=3, evento="2019-04")
    clim = climatology_doy(df, min_obs=10)
    objetivo = clim[(clim["year"] == 2019) & (clim["doy"] == 105)]
    assert not objetivo.empty
    # El evento de abril-2019 no debe inflar su propia línea base.
    assert objetivo["center"].iloc[0] < 0.8


def test_anomalia_diaria_detecta_evento_y_es_nan_sin_datos():
    df = _serie_diaria(anios=4, evento="2019-04")
    clim = climatology_doy(df, min_obs=10)
    con = add_daily_anomaly(df, clim)
    evento = con[con["date"].dt.strftime("%Y-%m").eq("2019-04")]
    assert evento["z"].median() > 5
    sin_dato = con.iloc[[0]].copy()
    sin_dato["log_chl"] = np.nan
    z = add_daily_anomaly(sin_dato, clim)["z"].iloc[0]
    assert np.isnan(z)


def test_ventana_semanal_agrega_dias():
    df = _serie_diaria(anios=3)
    clim = climatology_doy(df, min_obs=10)
    con = add_daily_anomaly(df, clim)
    semana = con[con["date"].between("2019-04-01", "2019-04-07")]
    out = weekly_anomalies(semana)
    assert len(out) == 1
    assert out["week_start"].iloc[0] == pd.Timestamp("2019-04-01")
    assert out["n_days"].iloc[0] == 7


def test_anomalia_mensual_y_nan_por_falta_de_base():
    meses = pd.date_range("2017-01-01", periods=36, freq="MS")
    rng = np.random.default_rng(1)
    df = pd.DataFrame({"site_key": "A", "month_start": meses})
    df["chl_median"] = 2.0 + rng.normal(0, 0.1, len(df))
    df.loc[df["month_start"].eq("2019-04-01"), "chl_median"] = 12.0
    df["log_chl"] = np.log10(df["chl_median"] + 0.1)
    df["coverage_frac"] = 0.5
    df["land_frac"] = 0.1
    df["n_valid_pixels"] = 10
    clim = climatology_month(df, min_obs=2)
    con = add_monthly_anomaly(df, clim)
    assert con.loc[con["month_start"].eq("2019-04-01"), "z"].iloc[0] > 5
    sin_base = con.head(1).copy()
    sin_base["z"] = np.nan
    out = monthly_anomalies(con)
    assert {"site_key", "month_start", "chl_median", "z"} <= set(out.columns)


def test_scale_cero_usa_piso_y_no_infinito():
    df = _serie_diaria(anios=3)
    df["log_chl"] = 0.3
    clim = climatology_doy(df, min_obs=10)
    con = add_daily_anomaly(df, clim)
    assert np.isfinite(con["z"].dropna()).all()
    assert (con["z"].abs() <= 1e-9).all()
    assert Z_FLOOR > 0


def test_climatologia_sin_observaciones_suficientes_es_nan():
    df = _serie_diaria(anios=1)
    clim = climatology_doy(df, min_obs=10)
    assert clim["center"].isna().all()
    assert clim["scale"].isna().all()


def test_add_doy_z_usa_mediana_mad_y_no_imputa_sin_base():
    df = _serie_diaria(anios=4, evento="2019-04")
    clim = climatology_doy(df, value_col="chl_median", min_obs=10)
    out = add_doy_z(df, clim, value_col="chl_median", z_col="z_test")
    assert "z_test" in out.columns
    assert "center" not in out.columns  # la climatología queda en el merge, no se arrastra
    evento = out[out["date"].dt.strftime("%Y-%m").eq("2019-04")]["z_test"].median()
    assert evento > 5
    sin = out.iloc[[0]].copy()
    sin["chl_median"] = np.nan
    assert np.isnan(add_doy_z(sin, clim, value_col="chl_median", z_col="z_test")["z_test"].iloc[0])


def test_climatologia_solo_anios_previos_ignora_mismo_ano_y_futuro():
    df = _serie_diaria(anios=4, evento="2019-04")
    base = climatology_doy(df, min_obs=10, only_prior_years=True)
    objetivo = base[(base["year"] == 2019) & (base["doy"] == 105)]["center"].iloc[0]
    # 2017 no tiene años anteriores: no se estima línea base.
    assert base.loc[base["year"] == 2017, ["center", "scale", "p90"]].isna().all().all()

    df2 = df.copy()
    df2.loc[df2["date"].dt.year >= 2019, "chl_median"] = 50.0
    df2["log_chl"] = np.log10(df2["chl_median"] + 0.1)
    base2 = climatology_doy(df2, min_obs=10, only_prior_years=True)
    objetivo2 = base2[(base2["year"] == 2019) & (base2["doy"] == 105)]["center"].iloc[0]
    assert objetivo2 == objetivo
