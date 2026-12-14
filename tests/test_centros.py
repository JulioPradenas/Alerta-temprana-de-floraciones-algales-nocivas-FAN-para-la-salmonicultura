"""Tests del crosswalk de centros ↔ ACS (criterio C1 de ``docs/protocolo_spike.md``).

Hay dos capas. La primera levanta una planilla sintética mínima y comprueba la
*lógica*: offsets de columnas, ``SIN ACS``, deduplicación del bloque 2 y regla
de votación. La segunda corre sobre la planilla real de SERNAPESCA y fija los
números medidos el 2026-12-14; se omite cuando ``data/`` no está (los datos no
se versionan), para que el CI siga siendo verde en un clon limpio.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from fan_risk.ingest.centros import (
    ACS_DISCREPANCIAS_ESPERADAS,
    ACS_SIN_ASIGNAR,
    build_crosswalk,
    crosswalk,
    load_centros,
    load_hoja3,
)

PLANILLA = Path("data/raw/sernapesca/planilla_FAN_20261214.xlsx")

requiere_planilla = pytest.mark.skipif(
    not PLANILLA.exists(),
    reason="planilla SERNAPESCA no descargada (data/ no se versiona)",
)


def _escribir_planilla_sintetica(destino: Path) -> Path:
    """Planilla mínima con el mismo layout de columnas que la real.

    ``Hoja3`` lleva 18 columnas porque los bloques viven en J:M y O:R; si el
    lector se equivoca de offset, este fixture lo delata. Las columnas D y E
    de ``Centros de cultivo`` se llenan con basura a propósito: la hoja real
    las trae y no deben llegar al resultado.
    """
    centros = pd.DataFrame(
        {
            "Centro": ["100001", "100002", "100003", "100004"],
            "ACS": ["10A", "43", ACS_SIN_ASIGNAR, "10B"],
            "MZ": ["1 X", "2 XI", "SIN MACROZONA", "1 X"],
            "basura_d": [None, None, None, None],
            "basura_e": [None, None, None, "120196"],
        }
    )
    # Hoja3: 18 columnas. A:C son la tabla de microalgas (irrelevante aquí).
    filas = []
    for _ in range(3):
        filas.append([f"microalga {_}", ">20", "mecanismo"] + [None] * 15)
    # Bloque 1 en J:M.
    filas.append([None] * 9 + ["X", "100001", "10A", "EMPRESA A"] + [None] * 5)
    filas.append([None] * 9 + ["XI", "100002", "43B", "EMPRESA B"] + [None] * 5)
    filas.append([None] * 9 + ["X", "100003", "58", "EMPRESA C"] + [None] * 5)
    # Bloque 2 en O:R, con un duplicado idéntico de 100004.
    for _ in range(2):
        filas.append([None] * 14 + ["X", "100004", "10A", "EMPRESA A"])
    filas.append([None] * 14 + ["XI", "100002", "43B", "EMPRESA B"])
    filas.append([None] * 14 + ["X", "100003", "58", "EMPRESA C"])
    filas.append([None] * 14 + ["X", "100001", "10A", "EMPRESA A"])

    hoja3 = pd.DataFrame(filas)
    with pd.ExcelWriter(destino, engine="openpyxl") as writer:
        centros.to_excel(writer, sheet_name="Centros de cultivo", index=False, header=True)
        hoja3.to_excel(writer, sheet_name="Hoja3", index=False, header=False)
    return destino


@pytest.fixture(scope="module")
def sintetica(tmp_path_factory: pytest.TempPathFactory) -> Path:
    destino = tmp_path_factory.mktemp("planilla") / "sintetica.xlsx"
    return _escribir_planilla_sintetica(destino)


class TestLoadCentros:
    def test_descarta_columnas_basura_y_conserva_universo(self, sintetica: Path):
        cc = load_centros(sintetica)
        assert len(cc) == 4
        assert list(cc.columns) == ["centro", "acs_declarada", "acs_cc", "macrozona"]

    def test_sin_acs_se_convierte_en_nulo_declarado(self, sintetica: Path):
        cc = load_centros(sintetica).set_index("centro")
        assert cc.loc["100003", "acs_cc"] is None or pd.isna(cc.loc["100003", "acs_cc"])
        assert not bool(cc.loc["100003", "acs_declarada"])
        assert bool(cc.loc["100001", "acs_declarada"])

    def test_macrozona_en_mayusculas(self, sintetica: Path):
        cc = load_centros(sintetica).set_index("centro")
        assert cc.loc["100001", "macrozona"] == "1 X"


class TestLoadHoja3:
    def test_separa_bloques(self, sintetica: Path):
        hoja = load_hoja3(sintetica)
        assert set(hoja.b1["centro"]) == {"100001", "100002", "100003"}
        assert set(hoja.b2["centro"]) == {"100001", "100002", "100003", "100004"}

    def test_deduplica_bloque_2_y_conserva_el_rastro(self, sintetica: Path):
        hoja = load_hoja3(sintetica)
        assert len(hoja.b2) == hoja.b2["centro"].nunique()
        # El fixture repite 100004 dos veces: ambos originales quedan a la vista.
        assert list(hoja.duplicados_b2["centro"]) == ["100004", "100004"]

    def test_lee_region_y_propietario(self, sintetica: Path):
        fila = load_hoja3(sintetica).b1.set_index("centro").loc["100002"]
        assert fila["region"] == "XI"
        assert fila["propietario"] == "EMPRESA B"


class TestReglaDeVotacion:
    def test_mayoria_gana_y_se_registra_el_origen(self, sintetica: Path):
        res = crosswalk(load_centros(sintetica), load_hoja3(sintetica))
        fila = res.centros.set_index("centro").loc["100002"]
        # cc dice "43", ambos bloques dicen "43B" -> gana 43B.
        assert fila["acs_final"] == "43B"
        assert fila["origen_acs"] == "b1+b2"
        assert bool(fila["conflicto"])

    def test_sin_acs_declarada_se_resuelve_con_hoja3(self, sintetica: Path):
        res = crosswalk(load_centros(sintetica), load_hoja3(sintetica))
        fila = res.centros.set_index("centro").loc["100003"]
        assert fila["acs_final"] == "58"
        assert fila["origen_acs"] == "b1+b2"

    def test_union_de_las_tres_fuentes(self, sintetica: Path):
        res = crosswalk(load_centros(sintetica), load_hoja3(sintetica))
        fila = res.centros.set_index("centro").loc["100001"]
        assert fila["origen_acs"] == "cc+b1+b2"
        assert not bool(fila["conflicto"])

    def test_cobertura_total_en_el_fixture(self, sintetica: Path):
        res = crosswalk(load_centros(sintetica), load_hoja3(sintetica))
        assert res.cobertura == 1.0
        assert res.n_acs == 3  # 10A, 43B, 58

    def test_centro_fuera_del_universo_se_reporta_con_su_bloque(self, tmp_path: Path):
        # Planilla donde ``Centros de cultivo`` ignora un centro que sí está
        # en Hoja3: debe aparecer en solo_hoja3, no perderse.
        destino = _escribir_planilla_sintetica(tmp_path / "recortada.xlsx")
        libro = pd.read_excel(destino, sheet_name=None, header=None)
        con_nombre = {"Centros de cultivo", "Hoja3"}
        assert set(libro) == con_nombre
        res = crosswalk(
            load_centros(destino).iloc[1:].reset_index(drop=True),  # sin 100001
            load_hoja3(destino),
        )
        assert "100001" in set(res.solo_hoja3["centro"])
        assert set(res.solo_hoja3.columns) >= {"centro", "bloque"}


@pytest.fixture(scope="module")
def resultado():
    """Cruce sobre la planilla real, calculado una vez por módulo."""
    if not PLANILLA.exists():  # pragma: no cover - el marcador ya lo salta
        pytest.skip("planilla SERNAPESCA no descargada")
    return build_crosswalk(PLANILLA)


@requiere_planilla
class TestPlanillaReal:
    """Números medidos el 2026-12-14. Si cambian, la planilla cambió."""

    def test_universo_de_1354_centros_sin_duplicados(self, resultado):
        assert len(resultado.centros) == 1354
        assert resultado.centros["centro"].nunique() == 1354

    def test_todos_los_centros_tienen_acs_asignable(self, resultado):
        assert resultado.centros["acs_final"].notna().all()
        assert resultado.cobertura == 1.0

    def test_84_areas_tras_desdoblar_43(self, resultado):
        # ``Centros de cultivo`` tiene 83 etiquetas; al distinguir 43A/43B
        # y recuperar 58 quedan 84.
        assert resultado.n_acs == 84

    def test_las_nueve_discrepancias_declaradas(self):
        cc = load_centros(PLANILLA).set_index("centro")
        b1 = load_hoja3(PLANILLA).b1.set_index("centro")
        medidas = {}
        for centro, (acs_cc, acs_b1) in ACS_DISCREPANCIAS_ESPERADAS.items():
            valor_cc = cc.loc[centro, "acs_cc"]
            valor_cc = ACS_SIN_ASIGNAR if pd.isna(valor_cc) else valor_cc
            assert valor_cc == acs_cc, f"{centro}: CC cambió de {acs_cc} a {valor_cc}"
            assert b1.loc[centro, "acs"] == acs_b1, f"{centro}: bloque 1 cambió"
            medidas[centro] = (valor_cc, acs_b1)
        assert medidas == ACS_DISCREPANCIAS_ESPERADAS

    def test_conflictos_entre_valores_no_nulos(self, resultado):
        # Los 9 desacuerdos con b1 incluyen 120123, que en CC es "SIN ACS":
        # ahí no hay conflicto de valores, sino una ACS que faltaba.
        assert len(resultado.conflictos) == 8
        assert "100068" in set(resultado.conflictos["centro"])

    def test_bloque_2_trae_nueve_filas_duplicadas(self, resultado):
        # 4 códigos con filas repetidas: 2 + 3 + 2 + 2 = 9 filas con keep=False.
        assert len(resultado.duplicados_b2) == 9
        assert set(resultado.duplicados_b2["centro"]) == {
            "100099",
            "100117",
            "100367",
            "110005",
        }

    def test_ocho_centros_solo_en_centros_de_cultivo(self, resultado):
        assert len(resultado.solo_cc) == 8
        assert "120099" in set(resultado.solo_cc["centro"])

    def test_la_region_falta_solo_donde_no_hay_hoja3(self, resultado):
        # La región vive en Hoja3. Los centros que no están en ningún bloque
        # se quedan sin ella, y son exactamente los 8 de solo_cc: no es un
        # error del cruce, es una carencia de la fuente.
        sin_region = set(resultado.centros.loc[resultado.centros["region"].isna(), "centro"])
        assert sin_region == set(resultado.solo_cc["centro"])
        assert len(sin_region) == 8

    def test_solo_tres_regiones_en_el_universo(self, resultado):
        # XIV e IX existen en Hoja3 pero no entre los centros de esta hoja.
        assert set(resultado.centros["region"].dropna()) == {"X", "XI", "XII"}
