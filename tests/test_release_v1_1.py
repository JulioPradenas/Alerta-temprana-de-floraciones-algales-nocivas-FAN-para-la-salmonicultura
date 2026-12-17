"""Consistencia de la versión 1.1.0 en metadata, changelog y cierre."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_version_1_1_0_en_metadata_y_paquete():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert project["project"]["version"] == "1.1.0"
    citation = yaml.safe_load((ROOT / "CITATION.cff").read_text())
    assert str(citation["version"]) == "1.1.0"
    init = (ROOT / "src/fan_risk/__init__.py").read_text()
    m = re.search(r'__version__\s*=\s*"([^"]+)"', init)
    assert m and m.group(1) == "1.1.0"


def test_changelog_tiene_v1_1_0_y_no_hay_en_preparacion_abierto():
    s = (ROOT / "CHANGELOG.md").read_text()
    assert "## v1.1.0 — 2026-12-17" in s
    assert "## v1.0.0 — 2026-12-16" in s
    assert "En preparación" not in s


def test_readme_apunta_a_release_v1_1_y_cierre():
    s = (ROOT / "README.md").read_text()
    assert "release-v1.1.0-green" in s
    assert "releases/tag/v1.1" in s
    assert "reports/v1.1_entrega.md" in s
    assert (ROOT / "reports/v1.1_entrega.md").exists()
