"""Catálogo de sitios de caso y controles por evento (criterio C4).

El protocolo pide **≥ 3 sitios de caso + 2 controles por evento**, con
centro/ACS y fuente (``docs/protocolo_spike.md``). Este módulo contiene la
lógica pura de validación del catálogo; los datos viven en
``reports/spike/C4_sites.csv`` y se regeneran con ``scripts/c4_sites.py``.

Definiciones fijadas aquí
-------------------------
- **Caso**: centro de la ACS afectada que la fuente del evento nombra o que
  pertenece a la ACS circunscrita por esa fuente.
- **Control**: centro de una ACS vecina que la fuente del evento *no* nombra
  como afectada en la ventana. Es una ausencia de reporte, no una prueba
  negativa; se documenta como limitación.
- Un sitio debe traer centro, ACS, coordenadas y al menos una fuente de evento
  y una de ubicación. Las coordenadas salen de SUBPESCA; el centro y la ACS,
  de la planilla FAN y del crosswalk C1.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path

MIN_CASOS = 3
MIN_CONTROLES = 2
ROLES = ("caso", "control")
EVENTOS = ("reloncavi_2016", "comau_2021", "magallanes_2026")
#: Catálogo ampliado: eventos cuyas ACS no estaban en el C4 original.
#: ``reloncavi_2023`` y ``reloncavi_2019_prealerta`` reutilizan los sitios de
#: ACS 2 del catálogo original y no se repiten aquí.
EVENTOS_C4_AMPLIADO = (
    "chiloe_pilpilehue_2019",
    "quellon_tepun_2020",
    "aysen_2022",
    "hornopiren_2024",
    "aysen_2024",
)


@dataclass(frozen=True)
class Sitio:
    """Una fila del catálogo C4."""

    evento: str
    rol: str
    centro: str
    acs: str
    nombre_sitio: str
    comuna: str
    titular: str
    lat: float
    lon: float
    fuente_centro_acs: str
    fuente_evento: str
    fuente_control: str
    fuente_ubicacion: str
    nota: str


def cargar_sitios(path: str | Path) -> list[Sitio]:
    """Lee ``C4_sites.csv`` y devuelve ``Sitio`` con ``lat``/``lon`` numéricos."""
    sitios: list[Sitio] = []
    with Path(path).open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            sitios.append(
                Sitio(
                    evento=row["evento"],
                    rol=row["rol"],
                    centro=row["centro"],
                    acs=row["acs"],
                    nombre_sitio=row["nombre_sitio"],
                    comuna=row["comuna"],
                    titular=row["titular"],
                    lat=float(row["lat"]),
                    lon=float(row["lon"]),
                    fuente_centro_acs=row["fuente_centro_acs"],
                    fuente_evento=row["fuente_evento"],
                    fuente_control=row.get("fuente_control", ""),
                    fuente_ubicacion=row["fuente_ubicacion"],
                    nota=row.get("nota", ""),
                )
            )
    return sitios


def validar_catalogo(
    sitios: list[Sitio], eventos: tuple[str, ...] = EVENTOS
) -> dict[str, dict[str, int]]:
    """Valida el mínimo C4 y devuelve el conteo por evento y rol.

    Raises
    ------
    ValueError
        Si falta un evento, un evento no alcanza 3 casos o 2 controles, un
        sitio no trae centro/ACS/fuente/coordenadas, hay centros duplicados o
        un control comparte ACS con un caso del mismo evento.
    """
    if not sitios:
        raise ValueError("catálogo vacío")

    problemas: list[str] = []
    por_evento: dict[str, dict[str, int]] = {}
    vistos: set[tuple[str, str]] = set()
    vistos_centro: set[str] = set()

    for s in sitios:
        if s.evento not in eventos:
            problemas.append(f"evento inesperado: {s.evento!r}")
        if s.rol not in ROLES:
            problemas.append(f"rol inesperado: {s.rol!r} (sitio {s.centro})")
        if not s.centro or not s.centro.isdigit():
            problemas.append(f"centro inválido: {s.centro!r}")
        if not s.acs:
            problemas.append(f"ACS vacía (centro {s.centro})")
        if not s.fuente_evento or not s.fuente_ubicacion or not s.fuente_centro_acs:
            problemas.append(f"falta fuente (centro {s.centro})")
        if not (math.isfinite(s.lat) and math.isfinite(s.lon)):
            problemas.append(f"coordenadas no finitas (centro {s.centro})")
        if not (-56.0 <= s.lat <= -17.0) or not (-76.0 <= s.lon <= -66.0):
            problemas.append(f"coordenadas fuera de Chile: {s.lat},{s.lon}")
        if (s.evento, s.centro) in vistos:
            problemas.append(f"centro duplicado en el evento {s.evento}: {s.centro}")
        vistos.add((s.evento, s.centro))
        if s.centro in vistos_centro:
            problemas.append(f"centro repetido en el catálogo: {s.centro}")
        vistos_centro.add(s.centro)
        if s.rol == "control" and not s.fuente_control:
            problemas.append(f"control sin fuente_control (centro {s.centro})")

        d = por_evento.setdefault(s.evento, {"caso": 0, "control": 0})
        d[s.rol] = d.get(s.rol, 0) + 1

    for evento in eventos:
        d = por_evento.setdefault(evento, {"caso": 0, "control": 0})
        if d.get("caso", 0) < MIN_CASOS:
            problemas.append(f"{evento}: {d.get('caso', 0)} casos < {MIN_CASOS}")
        if d.get("control", 0) < MIN_CONTROLES:
            problemas.append(f"{evento}: {d.get('control', 0)} controles < {MIN_CONTROLES}")
        acs_casos = {s.acs for s in sitios if s.evento == evento and s.rol == "caso"}
        acs_controles = {s.acs for s in sitios if s.evento == evento and s.rol == "control"}
        solape = acs_casos & acs_controles
        if solape:
            problemas.append(f"{evento}: control en la misma ACS que un caso: {solape}")

    if problemas:
        raise ValueError("C4 inválido:\n- " + "\n- ".join(problemas))
    return por_evento
