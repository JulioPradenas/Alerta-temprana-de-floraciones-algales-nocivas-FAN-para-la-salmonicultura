#!/usr/bin/env python
"""Genera el catálogo C4 de sitios de caso y controles por evento.

Uso::

    python scripts/c4_sites.py [--out-dir reports/spike]

Escribe ``C4_sites.csv`` con una fila por centro y evento (``caso``/``control``),
coordenadas, topónimo, ACS y fuentes. Los centros y la ACS salen de la planilla
FAN de SERNAPESCA y del crosswalk C1; las coordenadas, del MapServer oficial de
SUBPESCA (Concesiones de Acuicultura de Salmones, consultado el 2026-12-14).

El catálogo se valida con :func:`fan_risk.ingest.sitios.validar_catalogo` antes
de escribirlo: cada evento debe tener ≥ 3 casos y 2 controles, sin controles en
la ACS de un caso. El script requiere red (SUBPESCA) y no corre en CI.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fan_risk.ingest.sitios import Sitio, validar_catalogo

SALIDA = Path("reports/spike")
CROSSWALK = Path("reports/spike/C1_crosswalk.parquet")

PLANILLA_URL = (
    "https://www.sernapesca.cl/app/uploads/2018/03/"
    "planilla_seguimiento_contingencia_fan_v20260312.xlsx"
)
SUBPESCA_URL = (
    "https://geoportal.subpesca.cl/server/rest/services/IDE_PUBLICO/"
    "SRMPUB_ACUICULTURA_SALMONES/MapServer/0"
)
SERNAPESCA_REL_2019 = (
    "https://www.sernapesca.cl/noticias/"
    "sernapesca-activa-vigilancia-preventiva-ante-deteccion-de-microalgas-en-el-seno-de/"
)
SERNAPESCA_REL_2023 = (
    "https://www.sernapesca.cl/noticias/"
    "sernapesca-mantiene-vigilancia-en-seno-de-reloncavi-por-floraciones-algales-nocivas-que/"
)
SERNAPESCA_COMAU_2021 = (
    "https://www.sernapesca.cl/noticias/"
    "sernapesca-informa-contingencia-por-floraciones-algales-nocivas-fan-en-la-acs-17a-de-la/"
)
SERNAPESCA_MAG_2026 = (
    "https://www.sernapesca.cl/noticias/"
    "sernapesca-informo-activacion-de-planes-de-contingencia-por-floracion-algal-nociva-en-la-region-de-magallanes/; "
    "https://www.sernapesca.cl/noticias/"
    "sernapesca-fiscaliza-el-manejo-y-traslado-de-mortalidades-asociadas-a-evento-de-floracion-algal-en-centros-de-cultivo-de-magallanes/; "
    "https://www.sernapesca.cl/noticias/"
    "sernapesca-informo-el-termino-de-la-contingencia-de-mortalidades-masivas-por-fan-en-magallanes/"
)

P = "REP_SUBPESCA2.ADM_UOT.PULLINQUE4_T_ACUICULTURA."


def _acs_desde_crosswalk(path: Path = CROSSWALK) -> dict[str, str]:
    """ACS final del crosswalk C1, indexada por centro (vacío si no existe)."""
    if not path.exists():
        print(f"aviso: no existe {path}; no se verifica ACS contra C1", file=sys.stderr)
        return {}
    import pandas as pd

    df = pd.read_parquet(path)
    return {str(int(c)): str(a) for c, a in zip(df["centro"], df["acs_final"], strict=True)}


def _fetch_subpesca() -> dict[str, dict]:
    """Descarga la capa oficial de concesiones de salmones y la indexa por centro."""
    params = urlencode(
        {
            "f": "geojson",
            "where": "1=1",
            "outFields": "*",
            "returnGeometry": "true",
            "outSR": "4326",
        }
    )
    req = Request(f"{SUBPESCA_URL}/query?{params}", headers={"User-Agent": "fan-risk-c4/0.1"})
    with urlopen(req, timeout=120) as resp:  # noqa: S310 - URL fija del Estado
        doc = json.load(resp)

    por_centro: dict[str, dict] = {}
    for feat in doc.get("features", []):
        props = feat["properties"]
        centro = props.get(f"{P}N_CODIGOCENTRO")
        if centro is None:
            continue
        centro = str(centro)
        geom = feat.get("geometry") or {}
        coords = geom.get("coordinates")
        if not coords:
            continue
        ring = coords[0] if isinstance(coords[0][0][0], (int, float)) else coords[0][0]
        xs = [p[0] for p in ring]
        ys = [p[1] for p in ring]
        entrada = {
            "acs_sub": str(props.get(f"{P}AGRUPCONCESIONESID") or "").strip(),
            "comuna": str(props.get(f"{P}COMUNA") or "").strip(),
            "toponimo": str(props.get(f"{P}TOPONIMIO") or "").strip(),
            "titular": str(props.get(f"{P}TITULAR") or "").strip(),
            "lat": sum(ys) / len(ys),
            "lon": sum(xs) / len(xs),
        }
        if centro in por_centro:
            prev = por_centro[centro]
            prev["lat"] = (prev["lat"] + entrada["lat"]) / 2
            prev["lon"] = (prev["lon"] + entrada["lon"]) / 2
        else:
            por_centro[centro] = entrada
    return por_centro


EVENTOS = {
    "reloncavi_2016": {
        "fuente_evento": (
            "Mardones et al. 2021, STOTEN 766, https://doi.org/10.1016/j.scitotenv.2020.144383; "
            "León-Muñoz et al. 2018, https://doi.org/10.1038/s41598-018-19461-4; "
            f"SERNAPESCA ACS 2 = Seno de Reloncaví: {SERNAPESCA_REL_2019}; {SERNAPESCA_REL_2023}"
        ),
        "fuente_control": (
            "ACS 3A no es la ACS del evento: la fuente circunscribe la contingencia al "
            "Seno de Reloncaví (ACS 2). Control definido como centro de ACS vecina sin "
            "contingencia FAN declarada en la ventana; ausencia de reporte, no prueba negativa."
        ),
        "casos": ["100124", "102262", "103966"],
        "controles": ["100194", "100206"],
        "nota_caso": (
            "Caso a nivel de ACS 2: la fuente científica no individualiza los centros "
            "afectados en 2016; se usan 3 centros como réplicas espaciales de la ACS afectada."
        ),
        "nota_control": "Control en ACS 3A (Calbuco), fuera del Seno de Reloncaví.",
    },
    "comau_2021": {
        "fuente_evento": SERNAPESCA_COMAU_2021,
        "fuente_control": (
            "ACS 16 no aparece en el artículo del evento (solo ACS 17A). Control definido "
            "como centro de ACS vecina sin contingencia FAN declarada en la ventana; "
            "ausencia de reporte, no prueba negativa. 17B se descarta como control por su "
            "evento de abril-2024."
        ),
        "casos": ["101293", "102083", "102013", "102077", "102082"],
        "controles": ["103312", "104187"],
        "nota_caso": (
            "Centro nombrado en la noticia de SERNAPESCA del 2-abr-2021 (ACS 17A); "
            "6 centros activaron plan, 3 de Salmones Camanchaca activaron además plan de "
            "mortalidad pero la noticia no los individualiza. 'Loncochalgua' no se mapea "
            "a código en SUBPESCA."
        ),
        "nota_control": "Control en ACS 16 (Chaitén), no nombrada en el artículo del evento.",
    },
    "magallanes_2026": {
        "fuente_evento": SERNAPESCA_MAG_2026,
        "fuente_control": (
            "ACS 44 no aparece en las fuentes del evento (solo 43A/43B, Multiexport "
            "Patagonia). Control definido como centro de ACS vecina sin contingencia FAN "
            "declarada en la ventana; ausencia de reporte, no prueba negativa."
        ),
        "casos": ["120151", "120153", "120155", "120171", "120172", "120173", "120181"],
        "controles": ["120008", "120054"],
        "nota_caso": (
            "Centro de ACS 43A/43B del evento (Multiexport Patagonia); la noticia del "
            "9-oct-2026 nombra 'Taraba 7 y 8' sin código. Coordenadas en Seno Taraba "
            "(comuna de Natales), corrigen el proxy previo de Seno Skyring."
        ),
        "nota_control": "Control en ACS 44 (Nova Austral), no nombrada en las fuentes del evento.",
    },
}


def _filas(por_centro: dict[str, dict], acs_crosswalk: dict[str, str]) -> list[Sitio]:
    filas: list[Sitio] = []
    for evento, cfg in EVENTOS.items():
        for rol, codigos, nota in (
            ("caso", cfg["casos"], cfg["nota_caso"]),
            ("control", cfg["controles"], cfg["nota_control"]),
        ):
            for centro in codigos:
                if centro not in por_centro:
                    raise ValueError(
                        f"centro {centro} no está en la capa SUBPESCA ({evento}/{rol})"
                    )
                r = por_centro[centro]
                if not r["acs_sub"]:
                    raise ValueError(f"centro {centro} sin ACS en SUBPESCA")
                acs_c1 = acs_crosswalk.get(centro)
                if acs_c1 is not None and acs_c1 != r["acs_sub"]:
                    raise ValueError(
                        f"centro {centro}: ACS C1 {acs_c1!r} != ACS SUBPESCA {r['acs_sub']!r}"
                    )
                filas.append(
                    Sitio(
                        evento=evento,
                        rol=rol,
                        centro=centro,
                        acs=r["acs_sub"],
                        nombre_sitio=r["toponimo"],
                        comuna=r["comuna"],
                        titular=r["titular"],
                        lat=r["lat"],
                        lon=r["lon"],
                        fuente_centro_acs=(
                            "SERNAPESCA, planilla FAN v20260312 (centro+ACS); "
                            f"crosswalk C1. {PLANILLA_URL}"
                        ),
                        fuente_evento=cfg["fuente_evento"],
                        fuente_control=cfg["fuente_control"] if rol == "control" else "",
                        fuente_ubicacion=(
                            "SUBPESCA, Concesiones de Acuicultura de Salmones "
                            f"(MapServer IDE_PUBLICO, consultado 2026-12-14). {SUBPESCA_URL}"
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
    parser.add_argument("--out-dir", default=str(SALIDA))
    args = parser.parse_args(argv[1:])

    salidas = Path(args.out_dir)
    salidas.mkdir(parents=True, exist_ok=True)

    por_centro = _fetch_subpesca()
    filas = _filas(por_centro, _acs_desde_crosswalk())
    resumen = validar_catalogo(filas)
    _escribir_csv(filas, salidas / "C4_sites.csv")

    for evento, d in resumen.items():
        print(f"{evento:16s} casos={d['caso']} controles={d['control']}")
    print(f"escrito en : {salidas}/C4_sites.csv  ({len(filas)} filas)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
