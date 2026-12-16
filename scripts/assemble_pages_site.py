#!/usr/bin/env python
"""Ensambla el sitio estático para GitHub Pages (dashboard + reportes + docs)."""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def main() -> int:
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir(parents=True)
    shutil.copytree(ROOT / "reports", SITE / "reports")
    shutil.copytree(ROOT / "docs", SITE / "docs")
    for name in ("README.md", "LICENSE", "CITATION.cff", "CHANGELOG.md"):
        source = ROOT / name
        if source.exists():
            shutil.copy2(source, SITE / name)
    redirect = (
        "<!doctype html><html lang='es'><head><meta charset='utf-8'>"
        "<meta http-equiv='refresh' content='0; url=reports/dashboard/index.html'>"
        "<title>Monitor semanal FAN</title></head><body>"
        "<p><a href='reports/dashboard/index.html'>Abrir el monitor semanal FAN</a></p>"
        "</body></html>\n"
    )
    (SITE / "index.html").write_text(redirect, encoding="utf-8")
    print(f"site -> {SITE} ({sum(1 for _ in SITE.rglob('*'))} rutas)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
