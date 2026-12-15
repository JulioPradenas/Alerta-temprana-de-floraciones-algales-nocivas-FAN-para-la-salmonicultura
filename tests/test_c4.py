"""Tests del catálogo C4 (sitios de caso + controles por evento).

El catálogo es evidencia versionada (``reports/spike/C4_sites.csv``): estos
tests fijan el mínimo del protocolo y las decisiones de selección que se
tomaron con las fuentes oficiales. No usan red: las coordenadas quedaron
fijadas al consultar la capa de SUBPESCA el 2026-12-14.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from fan_risk.ingest.sitios import EVENTOS, Sitio, cargar_sitios, validar_catalogo

C4 = Path("reports/spike/C4_sites.csv")


@pytest.fixture(scope="module")
def sitios() -> list[Sitio]:
    return cargar_sitios(C4)


def _por_evento(sitios: list[Sitio], evento: str, rol: str) -> list[Sitio]:
    return [s for s in sitios if s.evento == evento and s.rol == rol]


class TestCatalogo:
    def test_minimo_c4_por_evento(self, sitios):
        resumen = validar_catalogo(sitios)
        assert set(resumen) == set(EVENTOS)
        for evento in EVENTOS:
            assert resumen[evento]["caso"] >= 3
            assert resumen[evento]["control"] >= 2

    def test_casos_y_controles_del_evento(self, sitios):
        rel = _por_evento(sitios, "reloncavi_2016", "caso")
        rel_ctrl = _por_evento(sitios, "reloncavi_2016", "control")
        assert {s.acs for s in rel} == {"2"}
        assert {s.acs for s in rel_ctrl} == {"3A"}
        assert {s.centro for s in rel} == {"100124", "102262", "103966"}

        com = _por_evento(sitios, "comau_2021", "caso")
        com_ctrl = _por_evento(sitios, "comau_2021", "control")
        assert {s.acs for s in com} == {"17A"}
        assert {s.acs for s in com_ctrl} == {"16"}
        # Los 5 centros que sí se mapean al artículo de SERNAPESCA (el 6.º,
        # Loncochalgua, no aparece en SUBPESCA y queda documentado en C4.md).
        assert {s.centro for s in com} == {"101293", "102083", "102013", "102077", "102082"}

        mag = _por_evento(sitios, "magallanes_2026", "caso")
        mag_ctrl = _por_evento(sitios, "magallanes_2026", "control")
        assert {s.acs for s in mag} == {"43A", "43B"}
        assert {s.acs for s in mag_ctrl} == {"44"}
        assert {s.centro for s in mag_ctrl} == {"120008", "120054"}

    def test_magallanes_esta_en_seno_taraba_no_en_skyring(self, sitios):
        # La primera medición C2 usó Skyring como proxy; C4 la corrigió. Este
        # test impide volver a mezclar ambos cuerpos de agua.
        for s in _por_evento(sitios, "magallanes_2026", "caso"):
            assert -52.1 < s.lat < -51.7
            assert -73.7 < s.lon < -73.2

    def test_todos_traen_fuente_evento_y_ubicacion(self, sitios):
        for s in sitios:
            assert s.fuente_evento
            assert s.fuente_ubicacion
            assert s.fuente_centro_acs
            assert "subpesca" in s.fuente_ubicacion.lower()
            if s.rol == "control":
                assert s.fuente_control
            else:
                assert s.fuente_control == ""

    def test_fuentes_clave_del_evento(self, sitios):
        rel = _por_evento(sitios, "reloncavi_2016", "caso")[0]
        assert "10.1016/j.scitotenv.2020.144383" in rel.fuente_evento
        assert "sernapesca.cl" in rel.fuente_evento

        com = _por_evento(sitios, "comau_2021", "caso")[0]
        assert "acs-17a" in com.fuente_evento

        mag = _por_evento(sitios, "magallanes_2026", "caso")[0]
        assert "magallanes" in mag.fuente_evento
        assert "floracion-algal" in mag.fuente_evento

    def test_validador_rechaza_catalogo_incompleto(self, sitios):
        malo = [s for s in sitios if not (s.evento == "comau_2021" and s.rol == "control")]
        with pytest.raises(ValueError, match="controles"):
            validar_catalogo(malo)

    def test_validador_rechaza_control_en_la_acs_del_caso(self, sitios):
        mag_ctrl = _por_evento(sitios, "magallanes_2026", "control")[0]
        contaminado = replace(mag_ctrl, acs="43A")
        malo = [s for s in sitios if s is not mag_ctrl] + [contaminado]
        with pytest.raises(ValueError, match="misma ACS"):
            validar_catalogo(malo)
