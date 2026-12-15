"""Tests de las dimensiones base E1.1 (``dim_centro`` y ``dim_acs``)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from fan_risk.dims import (
    N_ACS_ESPERADAS,
    N_CENTROS_ESPERADOS,
    build_dim_acs,
    build_dim_centro,
    validar_dims,
    write_dims,
)
from fan_risk.ingest.sitios import cargar_sitios

CROSSWALK = Path("reports/spike/C1_crosswalk.parquet")
SITES = Path("reports/spike/C4_sites.csv")


@pytest.fixture(scope="module")
def dims():
    crosswalk = pd.read_parquet(CROSSWALK)
    sitios = [s.centro for s in cargar_sitios(SITES)]
    centros = build_dim_centro(crosswalk, sitios)
    acs = build_dim_acs(centros)
    return centros, acs


class TestDimCentro:
    def test_conteo_y_clave(self, dims):
        centros, _ = dims
        assert len(centros) == N_CENTROS_ESPERADOS == 1354
        assert centros["codigo_centro"].nunique() == 1354
        assert not centros["codigo_centro"].duplicated().any()

    def test_columnas_y_tipos(self, dims):
        centros, _ = dims
        assert list(centros.columns) == [
            "codigo_centro",
            "acs",
            "origen_acs",
            "region",
            "macrozona",
            "sitio_ancla",
        ]
        for col in ("codigo_centro", "acs", "origen_acs", "region", "macrozona"):
            assert str(centros[col].dtype) == "string"
        assert str(centros["sitio_ancla"].dtype) == "bool"

    def test_sitio_ancla_marca_el_catalogo_c4(self, dims):
        centros, _ = dims
        assert int(centros["sitio_ancla"].sum()) == 21
        marcados = set(centros.loc[centros["sitio_ancla"], "codigo_centro"])
        assert {"100124", "120153", "103312", "120008"} <= marcados
        assert "100052" not in marcados  # centro fuera de C4

    def test_region_nula_solo_en_centros_sin_hoja3(self, dims):
        centros, _ = dims
        assert int(centros["region"].isna().sum()) == 8
        # 62 existe solo en "Centros de cultivo" y queda sin región.
        assert set(centros.loc[centros["acs"] == "62", "codigo_centro"]) == {
            "120099",
            "120100",
            "120105",
        }

    def test_rechaza_centro_duplicado(self):
        crosswalk = pd.read_parquet(CROSSWALK)
        with pytest.raises(ValueError, match="duplicado"):
            build_dim_centro(pd.concat([crosswalk, crosswalk.iloc[:1]], ignore_index=True))


class TestDimAcs:
    def test_conteo_y_suma(self, dims):
        centros, acs = dims
        assert len(acs) == N_ACS_ESPERADAS == 84
        assert acs["acs"].nunique() == 84
        assert int(acs["n_centros"].sum()) == len(centros)

    def test_columnas_y_tipos(self, dims):
        _, acs = dims
        assert list(acs.columns) == ["acs", "region", "n_centros"]
        assert str(acs["acs"].dtype) == "string"
        assert str(acs["region"].dtype) == "string"
        assert str(acs["n_centros"].dtype) == "int64"

    def test_conteos_conocidos(self, dims):
        _, acs = dims
        n = dict(zip(acs["acs"], acs["n_centros"], strict=True))
        assert n["18C"] == 60
        assert n["2"] == 53
        assert n["17A"] == 28
        assert n["43A"] == 3
        assert n["43B"] == 4
        assert n["62"] == 3
        assert n["58"] == 1

    def test_unica_region_por_acs_y_62_sin_region(self, dims):
        _, acs = dims
        assert acs["region"].isna().sum() == 1
        assert acs.loc[acs["acs"] == "62", "region"].isna().all()

    def test_rechaza_acs_con_dos_regiones(self, dims):
        centros, _ = dims
        malos = centros.copy()
        malos.loc[0, "acs"] = "2"
        malos.loc[0, "region"] = "XI"
        # El centro 0 ya no es de ACS 2; para forzar el conflicto, copiamos una
        # fila de ACS 2 con región distinta.
        fila = malos[malos["acs"] == "2"].iloc[0].copy()
        fila["codigo_centro"] = "999999"
        fila["region"] = "XI"
        with pytest.raises(ValueError, match="más de una región"):
            build_dim_acs(pd.concat([malos, fila.to_frame().T], ignore_index=True))


class TestParquet:
    def test_roundtrip_y_validacion(self, dims, tmp_path):
        centros, acs = dims
        p_centro, p_acs = write_dims(centros, acs, tmp_path)
        assert p_centro.exists() and p_acs.exists()
        leido_centro = pd.read_parquet(p_centro)
        leido_acs = pd.read_parquet(p_acs)
        pd.testing.assert_frame_equal(leido_centro, centros)
        pd.testing.assert_frame_equal(leido_acs, acs)

    def test_validar_rechaza_conteo_incorrecto(self, dims):
        centros, acs = dims
        with pytest.raises(ValueError, match="dim_centro"):
            validar_dims(centros.iloc[:-1], acs)
