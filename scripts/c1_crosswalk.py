#!/usr/bin/env python
"""Genera las evidencias del criterio C1 (crosswalk de centros ↔ ACS).

Uso::

    python scripts/c1_crosswalk.py [ruta_a_la_planilla]

Escribe en ``reports/spike/``:

``C1_crosswalk.parquet``
    Una fila por centro del universo (1.354) con la ACS final, su procedencia
    y las tres etiquetas de origen.
``C1_faltantes.csv``
    Todo lo que no cuadró, con una columna ``causa`` que explica el porqué.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from fan_risk.ingest.centros import PLANILLA_POR_DEFECTO, build_crosswalk

SALIDA = Path("reports/spike")


def _faltantes(res) -> pd.DataFrame:
    """Apila las cuatro categorías de "no cuadró" con su causa explícita.

    Se parte de ``res.centros`` y se le pega la causa, en vez de concatenar
    las sub-tablas: así los conflictos conservan región y macrozona, que solo
    viven en la tabla maestra.
    """
    causas: dict[str, str] = {}
    for centro in res.conflictos["centro"]:
        causas[str(centro)] = "conflicto_acs_entre_fuentes"
    for centro in res.solo_cc["centro"]:
        causas[str(centro)] = "solo_en_centros_de_cultivo"

    tabla = res.centros.loc[res.centros["centro"].isin(causas)].copy()
    tabla["causa"] = tabla["centro"].astype(str).map(causas)
    tabla = pd.concat(
        [
            tabla,
            res.centros.loc[res.centros["region"].isna()].assign(causa="sin_region_en_hoja3"),
        ],
        ignore_index=True,
    ).drop_duplicates(subset=["centro", "causa"])

    columnas = ["centro", "causa", "region", "macrozona", "acs_cc", "acs_b1", "acs_b2", "acs_final"]
    if len(res.solo_hoja3):
        fuera = res.solo_hoja3.rename(columns={"acs": "acs_final"})
        fuera["causa"] = "solo_en_hoja3_fuera_del_universo"
        for columna in columnas:
            if columna not in fuera:
                fuera[columna] = pd.NA
        tabla = pd.concat([tabla, fuera[columnas]], ignore_index=True)

    for columna in columnas:
        if columna not in tabla:
            tabla[columna] = pd.NA
    return tabla[columnas].sort_values(["causa", "centro"]).reset_index(drop=True)


def main(argv: list[str]) -> int:
    planilla = Path(argv[1]) if len(argv) > 1 else PLANILLA_POR_DEFECTO
    if not planilla.exists():
        print(f"No existe la planilla: {planilla}", file=sys.stderr)
        return 2

    res = build_crosswalk(planilla)
    SALIDA.mkdir(parents=True, exist_ok=True)

    columnas = [
        "centro",
        "region",
        "macrozona",
        "acs_cc",
        "acs_b1",
        "acs_b2",
        "acs_final",
        "origen_acs",
        "n_acs_distintas",
        "conflicto",
        "acs_declarada",
    ]
    res.centros[columnas].to_parquet(SALIDA / "C1_crosswalk.parquet", index=False)
    faltantes = _faltantes(res)
    faltantes.to_csv(SALIDA / "C1_faltantes.csv", index=False)

    print(f"planilla          : {planilla.name}")
    print(f"centros           : {len(res.centros)}")
    print(f"con ACS asignable : {int(res.centros['acs_final'].notna().sum())}")
    print(f"cobertura         : {res.cobertura:.4%}")
    print(f"ACS distintas     : {res.n_acs}")
    print(f"conflictos de ACS : {len(res.conflictos)}")
    print(f"solo en CC        : {len(res.solo_cc)}")
    print(f"solo en Hoja3     : {len(res.solo_hoja3)}")
    print(f"sin region        : {len(res.centros) - int(res.centros['region'].notna().sum())}")
    print(f"filas de faltantes: {len(faltantes)}")
    print(f"escrito en        : {SALIDA}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
