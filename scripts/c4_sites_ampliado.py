#!/usr/bin/env python
"""Genera el catálogo C4 ampliado para las ACS de los eventos nuevos.

El C4 original (``reports/spike/C4_sites.csv``) cubre tres eventos. Este script
agrega los cinco eventos nuevos cuyas ACS no estaban representadas (10B, 12A,
17B, 22B y 31A/30A/30B). ``reloncavi_2023`` reutiliza los cinco sitios de ACS 2
del C4 original (3 casos + 2 controles) y no se repite aquí; la prealerta de
2019 no es un evento de mortalidad y queda fuera de la evaluación primaria.

Criterio de selección (pre-registrado en ``reports/spike/C4_ampliado.md``):

* **Casos:** todos los centros con centro/ACS y coordenada en la capa oficial
  de SUBPESCA que pertenecen a la(s) ACS afectada(s) por la fuente. No se
  seleccionan centros por su valor de CHL.
* **Controles:** dos ACS no afectadas, de la misma región, con ≥ 3 centros,
  sin evento FAN en el catálogo 2011–2026 y elegidas por menor distancia entre
  centroides a cualquiera de las ACS del evento. De cada ACS de control se
  toman los dos centros con menor distancia al conjunto de ACS afectadas.
  Se excluyen 22C y 23C porque las fuentes de Aysén las mencionan con planes
  FAN o mortalidad por hipoxia (no son controles limpios).

Requiere red (SUBPESCA). Uso::

    PYTHONPATH=src .venv/bin/python scripts/c4_sites_ampliado.py
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path

import pandas as pd
import yaml

from fan_risk.ingest.sitios import EVENTOS_C4_AMPLIADO, Sitio, validar_catalogo

# ``c4_sites`` está en el mismo directorio; se reutiliza la consulta a SUBPESCA
# y la lectura del crosswalk para no duplicar la lógica de fuentes.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from c4_sites import (  # noqa: E402
    CROSSWALK,
    PLANILLA_URL,
    SUBPESCA_URL,
    _acs_desde_crosswalk,
    _fetch_subpesca,
)

ROOT = Path(__file__).resolve().parents[1]
CATALOGO_EVENTOS = ROOT / "reports/eventos/event_catalog.yaml"
C4_ORIGINAL = ROOT / "reports/spike/C4_sites.csv"
SALIDA = ROOT / "reports/spike/C4_sites_ampliado.csv"

#: ACS afectadas por cada evento (coinciden con event_catalog.yaml).
ACS_AFECTADAS = {
    "chiloe_pilpilehue_2019": ("10B",),
    "quellon_tepun_2020": ("12A",),
    "aysen_2022": ("31A", "30A", "30B"),
    "hornopiren_2024": ("17B",),
    "aysen_2024": ("22B",),
}

#: ACS que las fuentes mencionan con planes FAN o mortalidad por hipoxia:
#: no son controles limpios para los eventos de Aysén.
ACS_NO_CONTROL = {"22C", "23C"}

NOTA_CASO = {
    "chiloe_pilpilehue_2019": (
        "Caso a nivel de ACS 10B: la nota nombra el centro Pilpilehue, que no aparece "
        "en la capa SUBPESCA; se incluyen todos los centros con coordenadas de ACS 10B "
        "como réplicas espaciales. La fuente no da el código del centro."
    ),
    "quellon_tepun_2020": (
        "Caso a nivel de ACS 12A: la nota nombra Tepun (102043), que coincide con el "
        "centro 102043 de SUBPESCA; se incluyen todos los centros con coordenadas de "
        "ACS 12A como réplicas espaciales."
    ),
    "aysen_2022": (
        "La nota informa cinco centros con mortalidad en ACS 31A, 30A y 30B sin "
        "individualizarlos (Blumar 3, Salmones Austral 1, Aquachile 1); se incluyen "
        "todos los centros con coordenadas de esas ACS como réplicas espaciales."
    ),
    "hornopiren_2024": (
        "La nota informa 14 centros operando en ACS 17B, 6 con planes FAN y 2 con "
        "mortalidad masiva, sin nombrarlos; se incluyen todos los centros con "
        "coordenadas de ACS 17B como réplicas espaciales."
    ),
    "aysen_2024": (
        "La nota informa cinco centros con planes FAN y tres con mortalidad masiva "
        "en ACS 22B, sin nombrarlos; se incluyen todos los centros con coordenadas de "
        "ACS 22B como réplicas espaciales."
    ),
}


def _dist_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distancia equirectangular aproximada (km), suficiente para ordenar ACS."""
    mean_lat = math.radians((lat1 + lat2) / 2.0)
    dx = (lon1 - lon2) * 111.32 * math.cos(mean_lat)
    dy = (lat1 - lat2) * 110.574
    return math.hypot(dx, dy)


def _fuente_evento(catalogo: dict) -> str:
    urls = catalogo.get("fuente_url") or []
    return "SERNAPESCA: " + "; ".join(urls)


def _elegir_controles(
    afectadas: tuple[str, ...],
    centros: dict[str, dict],
    acs_evento: set[str],
    acs_originales: set[str],
    regiones: dict[str, str | None],
) -> list[str]:
    """Dos ACS de control: misma región, ≥3 centros y menor distancia al evento.

    Se excluyen además las ACS ya usadas por el C4 original (casos o controles)
    para que los centros de control de la ampliación sean todos nuevos.
    """
    acs_reg: dict[str, list[dict]] = {}
    for r in centros.values():
        if r["acs_sub"]:
            acs_reg.setdefault(r["acs_sub"], []).append(r)
    region_evento = {regiones.get(a) for a in afectadas if regiones.get(a)}
    acs_afectadas_datos = {a: acs_reg.get(a, []) for a in afectadas}
    candidatas: list[tuple[float, str]] = []
    for acs, filas in acs_reg.items():
        if acs in afectadas or acs in acs_evento or acs in acs_originales:
            continue
        if acs in ACS_NO_CONTROL or len(filas) < 3:
            continue
        if regiones.get(acs) not in region_evento:
            continue
        clat = sum(f["lat"] for f in filas) / len(filas)
        clon = sum(f["lon"] for f in filas) / len(filas)
        dist = min(
            _dist_km(
                clat,
                clon,
                sum(r["lat"] for r in acs_afectadas_datos[a]) / len(acs_afectadas_datos[a]),
                sum(r["lon"] for r in acs_afectadas_datos[a]) / len(acs_afectadas_datos[a]),
            )
            for a in afectadas
            if acs_afectadas_datos[a]
        )
        candidatas.append((dist, acs))
    candidatas.sort()
    return [acs for _, acs in candidatas[:2]]


def _centros_control_cercanos(
    acs_control: str, afectadas: tuple[str, ...], centros: dict[str, dict]
) -> list[str]:
    "Dos centros de la ACS de control más cercanos al conjunto de ACS afectadas."

    def dist(r: dict) -> float:
        return min(
            _dist_km(r["lat"], r["lon"], a["lat"], a["lon"])
            for c, a in centros.items()
            if a["acs_sub"] in afectadas
        )

    filas = [(dist(r), str(c)) for c, r in centros.items() if r["acs_sub"] == acs_control]
    filas.sort()
    return [c for _, c in filas[:2]]


def build(catalogo: dict, centros: dict[str, dict], crosswalk: dict[str, str]) -> list[Sitio]:
    eventos = {e["event_id"]: e for e in catalogo["events"]}
    regiones = {}
    for a in {r["acs_sub"] for r in centros.values() if r.get("acs_sub")}:
        regiones[a] = None
    # región de las ACS a partir del catálogo de hechos: se usa la '
    # 'region` de cada evento cuando es nula no es suficiente, por lo que se
    # lee de C1 para todos los centros.
    c1 = pd.read_parquet(CROSSWALK)
    c1["centro"] = c1["centro"].astype(str)
    for acs, grupo in c1.groupby("acs_final"):
        vals = grupo["region"].dropna()
        regiones[str(acs)] = str(vals.mode().iloc[0]) if len(vals) else None

    # Universo C1 ∩ SUBPESCA: un centro de C1 sin fila en SUBPESCA no tiene
    # coordenada y queda documentado, no se inventa.
    centros = {c: r for c, r in centros.items() if crosswalk.get(c) == r["acs_sub"]}
    acs_evento = {a for e in catalogo["events"] for a in (e.get("acs") or [])}
    base = pd.read_csv(C4_ORIGINAL)
    acs_originales = set(base["acs"].astype(str))
    filas: list[Sitio] = []
    for evento in EVENTOS_C4_AMPLIADO:
        afectadas = ACS_AFECTADAS[evento]
        controles = _elegir_controles(afectadas, centros, acs_evento, acs_originales, regiones)
        if len(controles) < 2:
            raise ValueError(f"{evento}: no hay dos ACS de control elegibles")
        nota_control = (
            f"Control en ACS {', '.join(controles)}: vecinas de la ACS afectada "
            f"({', '.join(afectadas)}), misma región, con al menos 3 centros y sin "
            "evento FAN en el catálogo 2011–2026. Se eligen por menor distancia "
            "entre centroides. Ausencia de reporte, no prueba negativa."
        )
        ev = eventos[evento]
        for rol, acs_lista, nota in (
            ("caso", afectadas, NOTA_CASO[evento]),
            ("control", tuple(controles), nota_control),
        ):
            for acs in acs_lista:
                codigos = (
                    sorted(c for c, r in centros.items() if r["acs_sub"] == acs)
                    if rol == "caso"
                    else sorted(_centros_control_cercanos(acs, afectadas, centros))
                )
                for centro in codigos:
                    r = centros[centro]
                    if r["acs_sub"] != acs:
                        raise ValueError(f"{centro}: ACS SUBPESCA {r['acs_sub']} != {acs}")
                    filas.append(
                        Sitio(
                            evento=evento,
                            rol=rol,
                            centro=centro,
                            acs=acs,
                            nombre_sitio=r["toponimo"],
                            comuna=r["comuna"],
                            titular=r["titular"],
                            lat=r["lat"],
                            lon=r["lon"],
                            fuente_centro_acs=(
                                "SERNAPESCA, planilla FAN; crosswalk C1 "
                                f"({CROSSWALK.name}). {PLANILLA_URL}"
                            ),
                            fuente_evento=_fuente_evento(ev),
                            fuente_control=nota_control if rol == "control" else "",
                            fuente_ubicacion=(
                                "SUBPESCA, Concesiones de Acuicultura de Salmones "
                                f"(MapServer IDE_PUBLICO, consultado 2026-12-16). {SUBPESCA_URL}"
                            ),
                            nota=nota,
                        )
                    )
    return filas


def _escribir_csv(filas: list[Sitio], destino: Path) -> None:
    columnas = [
        "evento",
        "rol",
        "centro",
        "acs",
        "nombre_sitio",
        "comuna",
        "titular",
        "lat",
        "lon",
        "fuente_centro_acs",
        "fuente_evento",
        "fuente_control",
        "fuente_ubicacion",
        "nota",
    ]
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=columnas)
        w.writeheader()
        for s in filas:
            w.writerow(
                {
                    "evento": s.evento,
                    "rol": s.rol,
                    "centro": s.centro,
                    "acs": s.acs,
                    "nombre_sitio": s.nombre_sitio,
                    "comuna": s.comuna,
                    "titular": s.titular,
                    "lat": f"{s.lat:.6f}",
                    "lon": f"{s.lon:.6f}",
                    "fuente_centro_acs": s.fuente_centro_acs,
                    "fuente_evento": s.fuente_evento,
                    "fuente_control": s.fuente_control,
                    "fuente_ubicacion": s.fuente_ubicacion,
                    "nota": s.nota,
                }
            )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(SALIDA))
    args = parser.parse_args(argv[1:])
    catalogo = yaml.safe_load(CATALOGO_EVENTOS.read_text(encoding="utf-8"))
    centros = _fetch_subpesca()
    crosswalk = _acs_desde_crosswalk()
    filas = build(catalogo, centros, crosswalk)
    resumen = validar_catalogo(filas, eventos=EVENTOS_C4_AMPLIADO)
    _escribir_csv(filas, Path(args.out))
    for evento in EVENTOS_C4_AMPLIADO:
        r = resumen[evento]
        print(f"{evento:24s} casos={r['caso']:3d} controles={r['control']:2d}")
    print(f"escrito en {args.out} ({len(filas)} filas; eventos={len(EVENTOS_C4_AMPLIADO)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
