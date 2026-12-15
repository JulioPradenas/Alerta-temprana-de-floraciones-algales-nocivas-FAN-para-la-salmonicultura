#!/usr/bin/env python
"""Ingesta piloto MY de CHL a Parquet particionado (S2, E2.1).

Uso::

    python scripts/ingest_my.py 4km --start 2021-04-01 --end 2021-04-30
    python scripts/ingest_my.py 300m --months 2021-04 --centros 100124,102083

El 4 km recorta 40–56°S / 66–78°O y escribe una partición por día dentro de
``year=/month=/day=``. El 300 m escribe buffers de ±0,05° de los centros C4
dentro de ``year=/month=/centro=``. Los datos van a ``data/processed/`` (no se
versionan). Requiere los extras ``sci`` + ``io`` y red.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from fan_risk.ingest.ingesta import ingest_my_4km, ingest_my_300m
from fan_risk.ingest.sitios import cargar_sitios

SITES = Path("reports/spike/C4_sites.csv")


def _fecha(valor: str) -> date:
    return date.fromisoformat(valor)


def _rango_meses(inicio: str, fin: str) -> list[str]:
    """Lista YYYY-MM inclusiva entre dos meses."""
    ay, am = (int(x) for x in inicio.split("-"))
    by, bm = (int(x) for x in fin.split("-"))
    meses = []
    while (ay, am) <= (by, bm):
        meses.append(f"{ay:04d}-{am:02d}")
        am += 1
        if am == 13:
            ay += 1
            am = 1
    return meses


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="producto", required=True)

    p4 = sub.add_parser("4km", help="MY 4 km diario, recorte regional")
    p4.add_argument("--start", type=_fecha, required=True)
    p4.add_argument("--end", type=_fecha, required=True)
    p4.add_argument("--out-dir", default="data/processed/chl_4km")
    p4.add_argument("--workers", type=int, default=4)

    p3 = sub.add_parser("300m", help="MY 300 m mensual, buffers de sitios C4")
    p3.add_argument("--months", nargs="+", help="YYYY-MM ...")
    p3.add_argument("--start-month", help="YYYY-MM (primero, inclusive)")
    p3.add_argument("--end-month", help="YYYY-MM (último, inclusive)")
    p3.add_argument("--all-months", action="store_true", help="2016-04 a 2026-10")
    p3.add_argument("--centros", help="lista separada por coma; por defecto todos los C4")
    p3.add_argument("--sites", default=str(SITES))
    p3.add_argument("--out-dir", default="data/processed/chl_300m")

    args = parser.parse_args(argv[1:])

    if args.producto == "4km":
        if args.end < args.start:
            print("--end no puede ser anterior a --start", file=sys.stderr)
            return 2
        escritos = ingest_my_4km(args.start, args.end, args.out_dir, workers=args.workers)
        print(f"4 km: {len(escritos)} particiones escritas en {args.out_dir}/")
        if escritos:
            print(f"  primera: {escritos[0]}")
            print(f"  última : {escritos[-1]}")
        return 0

    meses = args.months
    if args.all_months:
        meses = _rango_meses("2016-04", "2026-10")
    elif args.start_month or args.end_month:
        if not (args.start_month and args.end_month):
            print("--start-month y --end-month van juntos", file=sys.stderr)
            return 2
        meses = _rango_meses(args.start_month, args.end_month)
    if not meses:
        print("indica --months, --start-month/--end-month o --all-months", file=sys.stderr)
        return 2

    sitios = cargar_sitios(args.sites)
    if args.centros:
        pedidos = {c.strip() for c in args.centros.split(",") if c.strip()}
        sitios = [s for s in sitios if s.centro in pedidos]
        if not sitios:
            print("ningún centro del catálogo coincide con --centros", file=sys.stderr)
            return 2
    escritos = ingest_my_300m(sitios, meses, args.out_dir)
    print(f"300 m: {len(escritos)} particiones escritas en {args.out_dir}/")
    if escritos:
        print(f"  primera: {escritos[0]}")
        print(f"  última : {escritos[-1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
