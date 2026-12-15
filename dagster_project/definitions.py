"""Esqueleto Dagster del piloto (S1, E1.5).

El asset es deliberadamente dummy: verifica que el proyecto de Dagster carga y
se materializa. La ingesta real se conecta en S2 (assets MY/NRT, GLORIA,
ERA5). Para correr::

    pip install -e ".[orchestration]"
    dagster asset materialize -f dagster_project/definitions.py --select dim_centro_smoke
"""

from __future__ import annotations

from dagster import Definitions, asset


@asset
def dim_centro_smoke() -> dict[str, int]:
    """Asset dummy: fija los conteos base de E1.1 y demuestra que Dagster corre."""
    return {"centros": 1354, "acs": 84}


defs = Definitions(assets=[dim_centro_smoke])
