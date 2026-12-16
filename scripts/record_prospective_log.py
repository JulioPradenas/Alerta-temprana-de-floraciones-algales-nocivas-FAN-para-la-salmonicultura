#!/usr/bin/env python
"""Registra una emisión semanal del monitor en el log prospectivo 2026–27.

El log es una tabla de una fila por sitio y emisión. Solo registra emisiones con
``week_start >= 2026-12-21`` (fecha de inicio pre-registrada). Es idempotente: si
la emisión ya existe, no agrega filas.

Uso::

    PYTHONPATH=src .venv/bin/python scripts/record_prospective_log.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd

COLUMNS = [
    "emision",
    "cutoff_chl_4km",
    "site_key",
    "evento",
    "rol",
    "acs",
    "estado",
    "z_chl",
    "coverage_frac",
    "persistencia_chl",
    "source_chl",
    "protocol_sha256",
    "recorded_at",
]


def _protocol_sha(path: str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _init_log(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.stat().st_size == 0:
        pd.DataFrame(columns=COLUMNS).to_csv(path, index=False)


def append_emission(
    *,
    latest: pd.DataFrame,
    manifest: dict,
    log_path: Path,
    protocol_sha: str,
    start_date: date,
) -> int:
    """Agrega una emisión si corresponde; devuelve el número de filas nuevas."""
    _init_log(log_path)
    week = pd.Timestamp(manifest.get("emision") or latest["week_start"].max())
    if week.date() < start_date:
        return 0
    log = pd.read_csv(log_path)
    if "emision" in log.columns:
        log["emision"] = pd.to_datetime(log["emision"], errors="coerce").dt.date
        if (log["emision"] == week.date()).any():
            return 0
    now = datetime.now(UTC).isoformat(timespec="seconds")
    data = latest.copy()
    data["emision"] = week.date().isoformat()
    data["cutoff_chl_4km"] = pd.to_datetime(data["cutoff_chl_4km"]).dt.date.astype(str)
    data["recorded_at"] = now
    data["protocol_sha256"] = protocol_sha
    data["source_chl"] = data.get("source_chl", "nrt_4km")
    for col in COLUMNS:
        if col not in data.columns:
            data[col] = None
    nuevos = data[COLUMNS].copy()
    combined = pd.concat([log, nuevos], ignore_index=True)
    combined["emision"] = pd.to_datetime(combined["emision"]).dt.date
    combined = combined.sort_values(["emision", "site_key"], kind="stable")
    combined["emision"] = combined["emision"].astype(str)
    combined.to_csv(log_path, index=False)
    return len(nuevos)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--latest", default="data/processed/monitor_latest_site.parquet")
    parser.add_argument("--manifest", default="reports/monitor_weekly_manifest.json")
    parser.add_argument("--log", default="reports/prospective/prospective-log-2026-27.csv")
    parser.add_argument("--protocol", default="docs/protocolo_prospectivo.md")
    parser.add_argument("--start-date", default="2026-12-21")
    args = parser.parse_args(argv[1:])
    latest = pd.read_parquet(args.latest)
    manifest_path = Path(args.manifest)
    manifest = (
        json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    )
    start = date.fromisoformat(args.start_date)
    n = append_emission(
        latest=latest,
        manifest=manifest,
        log_path=Path(args.log),
        protocol_sha=_protocol_sha(args.protocol),
        start_date=start,
    )
    if n:
        print(f"prospectivo: {n} filas agregadas a {args.log}", flush=True)
    else:
        print(
            f"prospectivo: emisión no registrada (inicio {start.isoformat()} o ya existente)",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
