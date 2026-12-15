"""Tests del acceso al L4 300 m, la cobertura (C2) y la latencia NRT (C3).

Dos capas, como en ``test_centros.py``:

1. **Lógica pura** (siempre corre, sin red): ``coverage_stats`` sobre arrays
   sintéticos. Fija la definición de ``coverage_frac`` (válidos/total, con
   tierra en el denominador), las fracciones de señal sobre válidos y el
   comportamiento ante ventana vacía (``nan``, no 0: un mes vacío no es un
   mes con señal cero). También fija que ``flags`` desalineadas revienten en
   vez de producir un ``land_frac`` silenciosamente malo.
   Para C3: el cálculo de latencia y ``last_valid_day`` sobre un dataset
   sintético en memoria (retrocede hasta encontrar datos, respeta el límite).
2. **Red** (marcados ``network``, se omiten con ``-m 'not network'``): resuelven
   el STAC real y miden los tres sitios ancla en ambas versiones del producto.
   Fijan el hallazgo de C2: la reforcesión ``202611`` anula abr/jul-2016 y la
   ``202211`` no; Comau y Magallanes coinciden entre versiones. Si Copernicus
   publica una versión nueva y estos números cambian, el test lo delata en vez
   de dejar pasar un CSV obsoleto en silencio — igual que el fixture de la
   planilla real en C1. Los de C3 verifican el feed diario real (NRT y MY):
   el STAC declara un fin y el zarr lo respalda con datos en Comau.

Los valores fijados son los medidos el 2026-12-14 (ver ``reports/spike/C2.md``
y ``C3_latency.md``). Los tests de red de C3 comparan contra el instante real
de ejecución, no contra una fecha hardcodeada: siguen valiendo mañana.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import numpy as np
import pytest

from fan_risk.ingest.copernicus import (
    DATASET_MY_DIARIO,
    DATASET_NRT_DIARIO,
    PRODUCT_ID,
    PRODUCT_ID_NRT,
    SITIOS_ANCLA,
    UMBRAL_C2,
    UMBRAL_C3_DIAS,
    SiteBox,
    build_latency_report,
    coverage_stats,
    fetch_stac,
    last_valid_day,
    latency_days,
    measure_box,
    open_asset,
    passes_c2,
    passes_c3,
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

requires_xarray = pytest.mark.skipif(
    pytest.importorskip("xarray", reason="xarray no instalado (extra sci)") is None,
    reason="extra sci no instalado",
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
            assert s.n_valid == 439
            assert s.coverage_frac == pytest.approx(0.2168, abs=0.001)
            assert s.land_frac == pytest.approx(0.6958, abs=0.001)
            assert passes_c2(s)


class TestLatencyLogic:
    """Funciones puras de C3 (sin red). La única excepción es ``last_valid_day``,
    que opera sobre un ``xarray.Dataset`` sintético en memoria."""

    def test_umbral_c3_es_3_dias(self):
        assert UMBRAL_C3_DIAS == 3.0
        assert passes_c3(3.0)  # el borde pasa: ≤ 3 días
        assert passes_c3(1.96)
        assert not passes_c3(3.01)
        assert not passes_c3(float("nan"))  # sin dato no se aprueba por defecto

    def test_latency_days_fraccionario_y_tz(self):
        ref = datetime(2026, 12, 13, tzinfo=UTC)
        med = datetime(2026, 12, 14, 23, 2, 38, tzinfo=UTC)
        assert latency_days(ref, med) == pytest.approx(1.9602, abs=1e-3)
        # naive se interpreta como UTC en vez de explotar
        assert latency_days(datetime(2026, 12, 13), med) == pytest.approx(1.9602, abs=1e-3)
        assert latency_days(ref, ref) == 0.0

    @requires_xarray
    def test_last_valid_day_retrocede_hasta_encontrar_datos(self):
        xr = pytest.importorskip("xarray")
        # Ultimos 3 dias vacios; el 4o desde el final (2026-12-10) tiene datos.
        dias = [datetime(2026, 12, 7) + timedelta(days=i) for i in range(7)]
        chl = np.full((7, 4, 5), np.nan)
        chl[3, 0, 0] = 5.0  # 2026-12-10
        chl[0, 1, 1] = 3.0  # 2026-12-07 (no debe ganar: hay uno mas reciente)
        ds = xr.Dataset(
            {"CHL": (["time", "latitude", "longitude"], chl)},
            coords={
                "time": dias,
                "latitude": [-42.6, -42.5, -42.4, -42.3],
                "longitude": [-72.8, -72.7, -72.6, -72.5, -72.4],
            },
        )
        site = SITIOS_ANCLA["comau"]
        assert last_valid_day(ds, site) == "2026-12-10"
        # Con lookback=2 solo mira 13 y 12: ninguno tiene datos.
        assert last_valid_day(ds, site, max_lookback=2) is None

    @requires_xarray
    def test_last_valid_day_sin_datos_devuelve_none(self):
        xr = pytest.importorskip("xarray")
        dias = [datetime(2026, 12, 10) + timedelta(days=i) for i in range(3)]
        ds = xr.Dataset(
            {"CHL": (["time", "latitude", "longitude"], np.full((3, 2, 2), np.nan))},
            coords={
                "time": dias,
                "latitude": [-42.6, -42.5],
                "longitude": [-72.8, -72.7],
            },
        )
        assert last_valid_day(ds, SITIOS_ANCLA["comau"]) is None


@pytest.mark.network
@requires_sci_io
class TestLatenciaReal:
    """Feed diario real (NRT y MY). Lento: descarga el eje temporal y los
    últimos chunks de cada zarr. No entra en CI (sin red ni extras sci/io)."""

    @pytest.mark.slow
    def test_nrt_cumple_c3_y_stac_coincide_con_dato(self):
        ahora = datetime.now(UTC)
        rep = build_latency_report(
            "NRT diario 4 km (prueba)", PRODUCT_ID_NRT, f"{DATASET_NRT_DIARIO}_202311", ahora
        )
        assert rep.n_time > 1000  # serie diaria desde oct-2023
        assert rep.last_valid_day is not None
        # El STAC declara y el dato respalda: mismo día de cierre…
        assert rep.declared_and_observed_agree
        assert rep.last_day_axis == rep.last_valid_day
        # …y la observación no puede ser peor que la declaración por construcción.
        assert rep.latency_observed_days <= rep.latency_stac_days + 1e-9
        # El criterio C3 propiamente tal.
        assert passes_c3(rep.latency_observed_days)
        assert rep.latency_observed_days == pytest.approx(rep.latency_stac_days, abs=1 / 86400)

    @pytest.mark.slow
    def test_stac_diario_trae_end_datetime(self):
        doc = fetch_stac(PRODUCT_ID_NRT, f"{DATASET_NRT_DIARIO}_202311")
        assert doc["properties"]["end_datetime"]  # existe y no es null
        doc_my = fetch_stac(PRODUCT_ID, f"{DATASET_MY_DIARIO}_202611")
        assert doc_my["properties"]["end_datetime"]

    @pytest.mark.slow
    def test_my_diario_de_referencia_queda_fuera_del_umbral(self):
        ahora = datetime.now(UTC)
        rep = build_latency_report(
            "MY diario 4 km (referencia)",
            PRODUCT_ID,
            f"{DATASET_MY_DIARIO}_202611",
            ahora,
        )
        assert rep.last_valid_day is not None
        assert rep.latency_observed_days > UMBRAL_C3_DIAS
