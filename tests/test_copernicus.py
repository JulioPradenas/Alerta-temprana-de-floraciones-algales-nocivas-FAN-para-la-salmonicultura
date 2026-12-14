"""Tests del acceso al L4 300 m y de la medición de cobertura (criterio C2).

Dos capas, como en ``test_centros.py``:

1. **Lógica pura** (siempre corre, sin red): ``coverage_stats`` sobre arrays
   sintéticos. Fija la definición de ``coverage_frac`` (válidos/total, con
   tierra en el denominador), las fracciones de señal sobre válidos y el
   comportamiento ante ventana vacía (``nan``, no 0: un mes vacío no es un
   mes con señal cero). También fija que ``flags`` desalineadas revienten en
   vez de producir un ``land_frac`` silenciosamente malo.
2. **Red** (marcados ``network``, se omiten con ``-m 'not network'``): resuelven
   el STAC real y miden los tres sitios ancla en ambas versiones del producto.
   Fijan el hallazgo de C2: la reforcesión ``202611`` anula abr/jul-2016 y la
   ``202211`` no; Comau y Magallanes coinciden entre versiones. Si Copernicus
   publica una versión nueva y estos números cambian, el test lo delata en vez
   de dejar pasar un CSV obsoleto en silencio — igual que el fixture de la
   planilla real en C1.

Los valores fijados son los medidos el 2026-12-14 (ver ``reports/spike/C2.md``).
"""

from __future__ import annotations

import numpy as np
import pytest

from fan_risk.ingest.copernicus import (
    SITIOS_ANCLA,
    UMBRAL_C2,
    SiteBox,
    coverage_stats,
    measure_box,
    open_asset,
    passes_c2,
    resolve_asset,
)

# Recuadro Comau abr-2021, ya publicado en PLAN.md §3.1 y revalidado en C2:
# 1.258 válidos de 6.561, máximo 69,84, tierra 78,94 %.
COMAU_ESPERADO = {"n_total": 6561, "n_valid": 1258, "chl_max": 69.84}

requires_sci_io = pytest.mark.skipif(
    pytest.importorskip("xarray", reason="xarray no instalado (extra sci)") is None
    or pytest.importorskip("s3fs", reason="s3fs no instalado (extra io)") is None,
    reason="extras sci/io no instalados",
)


class TestCoverageStats:
    def test_definicion_denominador_total_con_tierra(self):
        # 4 válidos de 8 píxeles -> 50 %, aunque 2 de los inválidos son tierra.
        chl = np.array([[1.0, 2.0, np.nan, np.nan], [3.0, 4.0, np.nan, np.nan]])
        flags = np.array([[0, 0, 1, 1], [0, 0, 1, 1]], dtype="int8")
        s = coverage_stats(chl, flags)
        assert s.n_total == 8
        assert s.n_valid == 4
        assert s.coverage_frac == pytest.approx(0.5)
        assert s.land_frac == pytest.approx(0.5)
        assert s.coverage_water_frac == pytest.approx(1.0)

    def test_senal_sobre_validos_no_sobre_total(self):
        chl = np.array([10.0, 30.0, 60.0, np.nan])
        s = coverage_stats(chl)
        assert s.frac_gt20_valid == pytest.approx(2 / 3)
        assert s.frac_gt50_valid == pytest.approx(1 / 3)
        assert s.chl_max == 60.0
        assert s.chl_mean_valid == pytest.approx((10 + 30 + 60) / 3)

    def test_sin_flags_land_es_nan_no_cero(self):
        s = coverage_stats(np.array([1.0, np.nan]))
        assert np.isnan(s.land_frac)
        assert np.isnan(s.coverage_water_frac)
        assert s.coverage_frac == pytest.approx(0.5)

    def test_ventana_sin_validos_senal_nan_no_cero(self):
        s = coverage_stats(np.full((4, 4), np.nan), np.ones((4, 4), dtype="int8"))
        assert s.n_valid == 0
        assert s.coverage_frac == 0.0
        assert s.land_frac == pytest.approx(1.0)
        assert np.isnan(s.coverage_water_frac)  # todo es tierra: denominador vacío
        assert np.isnan(s.chl_max)
        assert np.isnan(s.frac_gt20_valid)

    def test_land_bit_distinto_de_uno_no_es_tierra(self):
        # flags=2 (otro bit) no debe contar como LAND con land_bit=1.
        chl = np.array([[1.0, np.nan]])
        flags = np.array([[2, 2]], dtype="int8")
        s = coverage_stats(chl, flags)
        assert s.land_frac == 0.0
        assert s.coverage_water_frac == pytest.approx(0.5)

    def test_flags_desalineadas_revientan(self):
        with pytest.raises(ValueError, match="flags shape"):
            coverage_stats(np.zeros((2, 2)), np.zeros((3, 3), dtype="int8"))

    def test_umbral_c2_es_15_porciento(self):
        assert UMBRAL_C2 == 0.15
        justo = coverage_stats(np.array([1.0] * 3 + [np.nan] * 17))
        bajo = coverage_stats(np.array([1.0] * 2 + [np.nan] * 18))
        assert justo.coverage_frac == pytest.approx(0.15)
        assert passes_c2(justo)
        assert not passes_c2(bajo)


class TestSitiosAncla:
    def test_tres_eventos_del_protocolo(self):
        assert set(SITIOS_ANCLA) == {"comau", "reloncavi", "magallanes"}
        assert SITIOS_ANCLA["comau"].mes_evento == "2021-04"
        assert SITIOS_ANCLA["reloncavi"].mes_evento == "2016-04"
        assert SITIOS_ANCLA["magallanes"].mes_evento == "2026-10"

    def test_recuadros_bien_formados(self):
        for site in SITIOS_ANCLA.values():
            assert isinstance(site, SiteBox)
            assert site.lat_min < site.lat_max
            assert site.lon_min < site.lon_max
            assert site.fuente  # ningún recuadro sin procedencia


@pytest.mark.network
@requires_sci_io
class TestProductoReal:
    """Corre contra el zarr público. Lento (descarga por chunks): no entra en CI."""

    def test_stac_resuelve_endpoint_y_bucket(self):
        endpoint, bucket, key = resolve_asset("202211")
        assert endpoint == "https://s3.waw3-1.cloudferro.com"
        assert bucket.startswith("mdl-arco-")
        assert key.endswith("timeChunked.zarr")

    @pytest.mark.slow
    def test_comau_abr2021_reproduce_plan(self):
        ds = open_asset("202211")
        _, _, s = measure_box(ds, SITIOS_ANCLA["comau"])
        assert s.n_total == COMAU_ESPERADO["n_total"]
        assert s.n_valid == COMAU_ESPERADO["n_valid"]
        assert s.chl_max == pytest.approx(COMAU_ESPERADO["chl_max"], abs=0.05)

    @pytest.mark.slow
    def test_regresion_202611_anula_abril_2016(self):
        # El hallazgo central de C2: la reprocesión nueva borra abr/jul-2016.
        ds_new = open_asset("202611")
        _, _, s_new = measure_box(ds_new, SITIOS_ANCLA["reloncavi"])
        assert s_new.n_valid == 0
        assert s_new.land_frac > 0.99

        ds_old = open_asset("202211")
        _, _, s_old = measure_box(ds_old, SITIOS_ANCLA["reloncavi"])
        assert s_old.n_total == s_new.n_total
        assert s_old.n_valid == 2704
        assert s_old.coverage_frac == pytest.approx(0.1739, abs=0.001)
        assert s_old.land_frac == pytest.approx(0.5522, abs=0.001)

    @pytest.mark.slow
    def test_magallanes_oct2026_supera_umbral_en_ambas_versiones(self):
        for version in ("202211", "202611"):
            ds = open_asset(version)
            _, _, s = measure_box(ds, SITIOS_ANCLA["magallanes"])
            assert s.n_valid == 11806
            assert s.coverage_frac == pytest.approx(0.3037, abs=0.001)
            assert passes_c2(s)
