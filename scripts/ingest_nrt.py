#!/usr/bin/env python
"""Ingesta piloto NRT 4 km diario a Parquet (S2, E2.2).

Uso::

    python scripts/ingest_nrt.py --start 2026-12-13 --end 2026-12-13

Mismo recorte regional (40–56°S / 66–78°O) y esquema que el MY 4 km; el feed
NRT es el que alimenta el modo sombra (C3, latencia ~2 días). Requiere los
extras ``sci`` + ``io`` y red.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date

from fan_risk.ingest.ingesta import ingest_nrt_4km


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, required=True)
    parser.add_argument("--out-dir", default="data/processed/chl_nrt_4km")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args(argv[1:])

    if args.end < args.start:
        print("--end no puede ser anterior a --start", file=sys.stderr)
        return 2
    escritos = ingest_nrt_4km(args.start, args.end, args.out_dir, workers=args.workers)
    print(f"NRT 4 km: {len(escritos)} particiones escritas en {args.out_dir}/")
    if escritos:
        print(f"  primera: {escritos[0]}")
        print(f"  última : {escritos[-1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
