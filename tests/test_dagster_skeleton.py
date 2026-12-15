"""Smoke test del esqueleto Dagster (E1.5).

Se omite si no está instalado el extra ``orchestration``; el CI instala solo
``.[dev]``. Cuando está, materializa el asset dummy en un job efímero.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

pytest.importorskip("dagster", reason="extra orchestration no instalado")


def _cargar_definiciones():
    ruta = Path(__file__).resolve().parents[1] / "dagster_project" / "definitions.py"
    spec = importlib.util.spec_from_file_location("dsh_dagster_defs", ruta)
    modulo = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(modulo)
    return modulo


def test_assets_definidos():
    modulo = _cargar_definiciones()
    claves = {k.to_user_string() for k in modulo.defs.resolve_asset_graph().get_all_asset_keys()}
    assert "dim_centro_smoke" in claves


def test_asset_dummy_se_materializa():
    from dagster import materialize

    modulo = _cargar_definiciones()
    resultado = materialize([modulo.dim_centro_smoke])
    assert resultado.success
    assert resultado.output_for_node("dim_centro_smoke") == {"centros": 1354, "acs": 84}
