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
