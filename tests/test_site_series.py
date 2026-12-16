"""Tests de agregación de píxeles a sitio (E3.1)."""

from __future__ import annotations

import numpy as np

from fan_risk.features.site_series import site_buffer_mask, summarize_site_pixels


def test_buffer_incluye_solo_pixeles_del_cuadro():
    lat = np.array([-42.0, -42.1, -42.0])
    lon = np.array([-72.0, -72.0, -72.2])
    mask = site_buffer_mask(lat, lon, lat=-42.0, lon=-72.0, buffer_deg=0.05)
    assert mask.tolist() == [True, False, False]


def test_resumen_no_imputa_si_no_hay_validos():
    chl = np.array([np.nan, np.nan])
    flags = np.array([1, 1])
    out = summarize_site_pixels(chl, flags)
    assert out["n_valid_pixels"] == 0
    assert out["coverage_frac"] == 0.0
    assert out["land_frac"] == 1.0
    assert np.isnan(out["chl_median"])


def test_resumen_excluye_tierra_y_reporta_cobertura():
    chl = np.array([1.0, 4.0, np.nan, 10.0])
    flags = np.array([0, 0, 1, 0])
    out = summarize_site_pixels(chl, flags)
    assert out["n_total_pixels"] == 4
    assert out["n_valid_pixels"] == 3
    assert out["n_land_pixels"] == 1
    assert out["coverage_frac"] == 0.75
    assert out["land_frac"] == 0.25
    assert out["chl_median"] == 4.0
    assert out["frac_gt10"] == 0.0


def test_build_site_daily_4km_agrega_buffer_y_fecha(tmp_path):
    import pandas as pd

    from fan_risk.features.site_series import build_site_daily_4km

    paths = []
    for i, fecha in enumerate(pd.to_datetime(["2011-01-01", "2011-01-02"])):
        frame = pd.DataFrame(
            {
                "time": [fecha],
                "latitude": [-42.0],
                "longitude": [-72.0],
                "chl": [2.0 + i],
                "flags": [0],
            }
        )
        path = tmp_path / f"day={i}.parquet"
        frame.to_parquet(path, index=False)
        paths.append(str(path))
    sites = pd.DataFrame(
        [
            {
                "site_key": "A",
                "evento": "e",
                "rol": "caso",
                "acs": "1",
                "lat": -42.0,
                "lon": -72.0,
            }
        ]
    )
    out = build_site_daily_4km(paths, sites)
    assert len(out) == 2
    assert out["chl_median"].tolist() == [2.0, 3.0]
    assert out["coverage_frac"].tolist() == [1.0, 1.0]
    assert (out["log_chl"] > 0).all()
