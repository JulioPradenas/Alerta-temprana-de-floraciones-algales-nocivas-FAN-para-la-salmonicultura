#!/usr/bin/env python
"""Construye ``dim_centro`` y ``dim_acs`` (E1.1, S1).

Uso::

    python scripts/build_dimensions.py [--crosswalk reports/spike/C1_crosswalk.parquet]
                                        [--sites reports/spike/C4_sites.csv]
                                        [--out-dir data/processed]

Lee el crosswalk C1 y el catálogo C4 (ambos versionados como evidencia) y
escribe ``data/processed/dim_centro.parquet`` y ``dim_acs.parquet``. Los
datos derivados no se versionan (``data/`` está en ``.gitignore``); el script
es la forma de regenerarlos.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from fan_risk.dims import build_dim_acs, build_dim_centro, validar_dims, write_dims
from fan_risk.ingest.sitios import cargar_sitios

CROSSWALK = Path("reports/spike/C1_crosswalk.parquet")
SITES = Path("reports/spike/C4_sites.csv")
SALIDA = Path("data/processed")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--crosswalk", default=str(CROSSWALK))
    parser.add_argument("--sites", default=str(SITES))
    parser.add_argument("--out-dir", default=str(SALIDA))
    args = parser.parse_args(argv[1:])

    crosswalk = Path(args.crosswalk)
    sites = Path(args.sites)
    if not crosswalk.exists():
        print(f"No existe el crosswalk: {crosswalk}", file=sys.stderr)
        return 2
    if not sites.exists():
        print(f"No existe el catálogo de sitios: {sites}", file=sys.stderr)
        return 2

    sitios = cargar_sitios(sites)
    centros = build_dim_centro(pd.read_parquet(crosswalk), [s.centro for s in sitios])
    acs = build_dim_acs(centros)
    validar_dims(centros, acs)
    p_centro, p_acs = write_dims(centros, acs, args.out_dir)

    print(
        f"dim_centro : {len(centros):4d} filas  (sitio_ancla={int(centros['sitio_ancla'].sum())})"
    )
    print(f"dim_acs    : {len(acs):4d} filas  (suma centros={int(acs['n_centros'].sum())})")
    print(f"región nula: {int(centros['region'].isna().sum())} centros")
    print(f"escrito en : {p_centro.parent}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
