#!/usr/bin/env python
"""Ejecuta y valida la actualización semanal del monitor FAN (S6).

Regenera dashboard, boletín, último corte por sitio y un manifiesto auditable con
el hash del protocolo. No descarga datos: asume que la tabla as-of y las fuentes
locales ya fueron actualizadas por la ingesta.

Uso::

    PYTHONPATH=src .venv/bin/python scripts/update_monitor_weekly.py

Para programarlo los lunes, ver ``docs/operacion_monitor.md``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "docs" / "protocolo_monitoreo.md"
HTML = ROOT / "reports" / "dashboard" / "index.html"
BULLETIN = ROOT / "reports" / "monitor_semanal.md"
LATEST = ROOT / "data" / "processed" / "monitor_latest_site.parquet"
MANIFEST = ROOT / "reports" / "monitor_weekly_manifest.json"
BUILD = ROOT / "scripts" / "build_monitor_dashboard.py"
LIVE_BUILD = ROOT / "scripts" / "build_nrt_live_monitor.py"
NRT_DAILY = ROOT / "data" / "processed" / "fact_site_day_nrt_4km.parquet"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _protocol_version() -> str | None:
    text = PROTOCOL.read_text(encoding="utf-8")
    match = re.search(r"\*\*Versión:\*\*\s*([^\s]+)", text)
    return match.group(1) if match else None


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv[1:])
    env = os.environ.copy()
    existente = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(ROOT / "src") + (os.pathsep + existente if existente else "")
    if NRT_DAILY.exists() and LIVE_BUILD.exists():
        subprocess.run(
            [sys.executable, str(LIVE_BUILD)],
            cwd=ROOT,
            env=env,
            check=True,
        )
    subprocess.run(
        [sys.executable, str(BUILD)],
        cwd=ROOT,
        env=env,
        check=True,
    )
    if not HTML.exists() or not BULLETIN.exists():
        raise RuntimeError("no se generaron el dashboard o el boletín")
    protocol_sha = _sha256(PROTOCOL)
    html_text = HTML.read_text(encoding="utf-8")
    bulletin_text = BULLETIN.read_text(encoding="utf-8")
    required = {
        "dashboard_hash": protocol_sha in html_text,
        "bulletin_hash": protocol_sha in bulletin_text,
        "dashboard_disclaimer": "no es alerta temprana validada" in html_text.lower(),
        "bulletin_disclaimer": "no es alerta temprana validada" in bulletin_text.lower(),
        "dashboard_method": "Metodología" in html_text,
        "dashboard_acs": "Resumen por ACS" in html_text,
    }
    fallos = [k for k, ok in required.items() if not ok]
    if fallos:
        raise RuntimeError("salidas incompletas: " + ", ".join(fallos))
    chl_source = "CHL 4 km NRT" if "CHL 4 km NRT" in html_text else "CHL 4 km MY"
    match = re.search(r"emisión (\d{4}-\d{2}-\d{2})", bulletin_text)
    tipo_match = re.search(r"\*\*Generado:\*\* ([^·\n]+)", bulletin_text)
    emitido = datetime.now(UTC).isoformat(timespec="seconds")
    manifest = {
        "generated_at": emitido,
        "emision": match.group(1) if match else None,
        "generated_label": tipo_match.group(1).strip().rstrip(".") if tipo_match else None,
        "protocol_version": _protocol_version(),
        "protocol_sha256": protocol_sha,
        "chl_source": chl_source,
        "checks": required,
        "artifacts": {
            "dashboard": {
                "path": str(HTML.relative_to(ROOT)),
                "sha256": _sha256(HTML),
            },
            "bulletin": {
                "path": str(BULLETIN.relative_to(ROOT)),
                "sha256": _sha256(BULLETIN),
            },
            "latest_site": {
                "path": str(LATEST.relative_to(ROOT)),
                "sha256": _sha256(LATEST) if LATEST.exists() else None,
            },
        },
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"monitor semanal OK: emisión {manifest['emision']}; "
        f"protocolo sha256={protocol_sha[:12]}…; manifiesto={MANIFEST.relative_to(ROOT)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
