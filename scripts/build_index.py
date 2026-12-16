#!/usr/bin/env python
"""Aplica el índice v0 explicable a la tabla semanal por sitio (E3.3).

Uso::

    PYTHONPATH=src .venv/bin/python scripts/build_index.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from fan_risk.index import DEFAULT_CONFIG_PATH, add_risk_index, cargar_config


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--features", default="data/processed/fact_ambient_site_week.parquet")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG_PATH))
    parser.add_argument("--out-dir", default="data/processed")
    args = parser.parse_args(argv[1:])

    cfg = cargar_config(args.config)
    features = pd.read_parquet(args.features)
    result = add_risk_index(features, cfg)
    out = Path(args.out_dir) / "risk_site_week.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    result.to_parquet(out, index=False)
    print(f"índice v0: {len(result)} filas -> {out}", flush=True)
    print(result["risk_level"].value_counts().to_string(), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
