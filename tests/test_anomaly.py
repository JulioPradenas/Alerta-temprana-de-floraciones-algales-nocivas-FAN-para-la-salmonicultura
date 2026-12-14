"""Tests de las anomalías robustas (PLAN.md §7.1)."""

from __future__ import annotations

import numpy as np
import pytest

from fan_risk.anomaly import (
    CHL_EPS,
    MAD_TO_SIGMA,
    anomaly_z,
    log_chlorophyll,
    robust_center_scale,
)


class TestLogChlorophyll:
    def test_aplica_suelo_para_evitar_log_cero(self):
        out = log_chlorophyll(np.array([0.0]))
        assert out[0] == pytest.approx(np.log10(CHL_EPS))

    def test_conserva_nan_de_entrada(self):
        out = log_chlorophyll(np.array([1.0, np.nan, 10.0]))
        assert np.isnan(out[1])
        assert np.isfinite(out[0]) and np.isfinite(out[2])

    def test_marca_negativos_como_invalidos(self):
        # Clorofila negativa es un artefacto de recuperación, no un dato.
        out = log_chlorophyll(np.array([-0.5, 1.0]))
        assert np.isnan(out[0])
        assert np.isfinite(out[1])

    def test_es_monotona(self):
        chl = np.array([0.1, 1.0, 10.0, 100.0])
        out = log_chlorophyll(chl)
        assert np.all(np.diff(out) > 0)

    def test_preserva_la_forma(self):
        chl = np.arange(12, dtype="float64").reshape(3, 4)
        assert log_chlorophyll(chl).shape == (3, 4)


class TestRobustCenterScale:
    def test_recupera_mediana_y_sigma(self):
        # Serie sesgada a propósito: la media se iría con el valor extremo,
        # la mediana y el MAD no.
        values = np.array([1.0, 1.0, 1.0, 1.0, 100.0])
        center, scale = robust_center_scale(values)
        assert center == 1.0
        assert scale == pytest.approx(MAD_TO_SIGMA * 0.0)

    def test_ignora_nan(self):
        a = robust_center_scale(np.array([5.0, 5.0, 5.0, np.nan]))
        b = robust_center_scale(np.array([5.0, 5.0, 5.0]))
        assert a[0] == b[0]
        assert a[1] == b[1]

    def test_sin_datos_finitos_devuelve_nan(self):
        center, scale = robust_center_scale(np.array([np.nan, np.nan]))
        assert np.isnan(center) and np.isnan(scale)

    def test_mad_es_robusto_a_un_outlier(self):
        rng = np.random.default_rng(0)
        base = rng.normal(size=200)
        limpio = robust_center_scale(base)[1]
        con_outlier = robust_center_scale(np.append(base, 1000.0))[1]
        # La desviación estándar clásica explotaría; el MAD apenas se mueve.
        assert abs(con_outlier - limpio) / limpio < 0.1


class TestAnomalyZ:
    def test_detecta_un_evento_sobre_la_base(self):
        rng = np.random.default_rng(42)
        base = np.abs(rng.normal(loc=1.0, scale=0.2, size=500))
        evento = 70.0  # orden del bloom de Comau 2021
        z = anomaly_z(evento, baseline=base)
        assert z > 5

    def test_valor_tipico_queda_cerca_de_cero(self):
        rng = np.random.default_rng(7)
        base = np.abs(rng.normal(loc=2.0, scale=0.3, size=500))
        z = anomaly_z(2.0, baseline=base)
        assert abs(z) < 1.5

    def test_scale_cero_devuelve_nan_no_inf(self):
        # Serie constante: dividir por cero daría inf, que rompe umbrales.
        z = anomaly_z(np.array([2.0, 3.0]), center=0.0, scale=0.0)
        assert np.all(np.isnan(z))

    def test_preserva_forma_de_la_entrada(self):
        rng = np.random.default_rng(1)
        base = np.abs(rng.normal(loc=1.0, scale=0.3, size=100))
        grid = np.array([[1.0, 2.0], [3.0, np.nan]])
        assert anomaly_z(grid, baseline=base).shape == (2, 2)

    def test_usa_center_y_scale_si_se_entregan(self):
        z = anomaly_z(np.array([10.0]), center=0.0, scale=1.0)
        assert z[0] == pytest.approx(np.log10(10.0 + CHL_EPS))

    def test_es_antisimetrico_respecto_de_la_mediana(self):
        base = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        center, scale = robust_center_scale(log_chlorophyll(base))
        arriba = anomaly_z(8.0, center=center, scale=scale)
        abajo = anomaly_z(0.2, center=center, scale=scale)
        assert arriba > 0 and abajo < 0
