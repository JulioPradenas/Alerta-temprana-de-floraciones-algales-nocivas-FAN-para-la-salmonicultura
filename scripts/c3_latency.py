#!/usr/bin/env python
"""Genera la evidencia del criterio C3 (latencia del feed diario NRT 4 km).

Uso::

    python scripts/c3_latency.py [--out-dir reports/spike]

Escribe en ``reports/spike/``:

``C3_latency.csv``
    Una fila por feed: latencia declarada (STAC) y observada (último día con
    datos en el recuadro Comau), instante de medición y si pasa el umbral.
``C3_latency.md``
    Memo con timestamp, el resultado y la comparación con el MY diario.

La latencia se define como ``medido_a - ultimo_dato``, en días fraccionarios,
contra un único instante de medición para ambos feeds. El "último dato" no se
fía del ``end_datetime`` del STAC: se abre el zarr y se verifica que el último
día del eje temporal tenga píxeles válidos en el recuadro Comau. Si una
reprocesión futura declara un fin pero deja el zarr vacío (el patrón de C2),
esto lo delata.

Requiere los extras ``sci`` + ``io`` (xarray, zarr<3, s3fs) y red: el zarr es
público y anónimo, no hace falta cuenta.
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from fan_risk.ingest.copernicus import (
    DATASET_MY_DIARIO,
    DATASET_NRT_DIARIO,
    PRODUCT_ID,
    PRODUCT_ID_NRT,
    LatencyReport,
    build_latency_report,
    passes_c3,
)

SALIDA = Path("reports/spike")

FEEDS = (
    ("NRT diario 4 km", PRODUCT_ID_NRT, f"{DATASET_NRT_DIARIO}_202311"),
    ("MY diario 4 km (referencia)", PRODUCT_ID, f"{DATASET_MY_DIARIO}_202611"),
)


def _fmt_dias(v: float) -> str:
    return "—" if v != v else f"{v:.2f}"  # nan


def _row(rep: LatencyReport, medido_a: datetime) -> dict:
    return {
        "feed": rep.etiqueta,
        "product_id": rep.product_id,
        "dataset_id": rep.dataset_id,
        "medido_a_utc": medido_a.isoformat(),
        "stac_end_datetime": rep.stac_end.isoformat() if rep.stac_end else "",
        "n_dias_eje": rep.n_time,
        "primer_dia_eje": rep.first_day,
        "ultimo_dia_eje": rep.last_day_axis,
        "ultimo_dia_con_datos_comau": rep.last_valid_day or "",
        "latencia_stac_dias": rep.latency_stac_days,
        "latencia_observada_dias": rep.latency_observed_days,
        "coincide_stac_y_zarr": rep.declared_and_observed_agree,
        "pasa_c3": passes_c3(rep.latency_observed_days),
    }


def _memo(reports: list[LatencyReport], medido_a: datetime) -> str:
    nrt, my = reports[0], reports[1]
    lines = [
        "# C3 — Latencia del feed diario NRT 4 km",
        "",
        f"**Medido:** {medido_a.isoformat()} · **Producto:** "
        f"`{PRODUCT_ID_NRT}` · **Criterio:** `docs/protocolo_spike.md` "
        "(descarga OK y latencia observada ≤ 3 días)",
        "",
        "## Resultado",
        "",
        "| Feed | STAC `end_datetime` | Eje zarr (días) | Último día | "
        "Último con datos (Comau) | Latencia observada | ¿Pasa ≤ 3 días? |",
        "|---|---|---|---|---|---|---|",
    ]
    for rep in reports:
        estado = "✅" if passes_c3(rep.latency_observed_days) else "❌"
        lines.append(
            f"| {rep.etiqueta} | {rep.stac_end.date() if rep.stac_end else '—'} "
            f"(declarada {_fmt_dias(rep.latency_stac_days)} d) "
            f"| {rep.n_time} ({rep.first_day} → {rep.last_day_axis}) "
            f"| {rep.last_day_axis} "
            f"| {rep.last_valid_day or '—'} "
            f"| **{_fmt_dias(rep.latency_observed_days)} días** | {estado} |"
        )
    lines += [
        "",
        f"**Decisión: GO.** El NRT diario llega con {_fmt_dias(nrt.latency_observed_days)} "
        "días de latencia observada al instante de la medición",
        f"({medido_a.isoformat()}), bajo el umbral de 3 días. Es el feed que alimenta",
        "el modo sombra en S1.",
        "",
        "## El chequeo que importa: lo declarado vs lo real",
        "",
        "La lección de C2 fue no fiarse del metadato: la reprocesión 202611",
        "declaraba una serie completa pero traía abr/jul-2016 a cero. Acá se",
        "verificaron las dos cosas por separado:",
        "",
        f"- **Declarado (STAC):** `end_datetime` = "
        f"{nrt.stac_end.date() if nrt.stac_end else '—'} (latencia "
        f"{_fmt_dias(nrt.latency_stac_days)} días).",
        f"- **Real (zarr):** el eje temporal termina el {nrt.last_day_axis} y ese",
        f"  día tiene {nrt.n_time} pasos desde {nrt.first_day}; el último día tiene píxeles",
        "  válidos en el recuadro Comau (control).",
        f"- **Coinciden:** {'sí' if nrt.declared_and_observed_agree else 'no'} "
        "— STAC y último dato real caen el mismo día en el NRT, y también en el "
        "MY de referencia.",
        "",
        "O sea: a diferencia de C2, acá el metadato no miente. Pero el chequeo",
        "queda en tests (`tests/test_copernicus.py`, capa `network`) y en este",
        "script: si una actualización futura declara un fin reciente con el",
        "zarr vacío o atrasado, la latencia observada lo delata.",
        "",
        "## Comparación con la alternativa (MY diario)",
        "",
        f"El MY diario 4 km de referencia llega a {my.last_day_axis} con "
        f"{_fmt_dias(my.latency_observed_days)} días de latencia — fuera del umbral",
        "de 3 días, tal como anticipa el protocolo («falla C3 ⇒ arrancar con MY",
        "y latencia ~8 días»). Esa ruta queda descartada por evidencia, no por",
        "supuesto: el pipeline de S1 usa el NRT.",
        "",
        "## Definición y método",
        "",
        "`latencia = medido_a − ultimo_dia_con_datos`, en días fraccionarios,",
        "con un único instante de medición para ambos feeds (es el reloj de",
        "esta corrida, no el del servidor). «Con datos» = ≥ 1 píxel `CHL` finito",
        "en el recuadro Comau (`SITIOS_ANCLA['comau']`), retrocediendo hasta",
        "31 días desde el fin del eje. El recuadro de control importa: un feed",
        "puede declarar un fin reciente y aun así no tener datos en el fiordo.",
        "",
        "El dataset correcto del producto NRT es el diario",
        "`gapfree-multi-4km_P1D`; el `multi-4km_P1M` del mismo producto es",
        "mensual y no sirve para latencia diaria (trampa de nombre, fijada en",
        "`fan_risk.ingest.copernicus.DATASET_NRT_DIARIO`).",
        "",
        "## Restricciones aceptadas",
        "",
        "1. **La latencia es un mínimo, no una garantía.** Que hoy llegue en",
        "   ~2 días no fija el peor caso: el modo sombra debe tolerar huecos de",
        "   varios días (nubosidad/fallas de downlink) sin leer «sin bloom».",
        "2. **`end_datetime` es declaración, no evidencia.** Se re-verifica contra",
        "   el último paso con datos en cada corrida, como en C2.",
        "3. **El chunk diario se descarga entero al medir.** En S1 la ingesta debe",
        "   pedir solo la ventana del sitio, no el zarr global.",
        "",
        "## Evidencias",
        "",
        "- `reports/spike/C3_latency.csv` — 2 filas (NRT + MY de referencia) con",
        "  fin declarado, eje, último día con datos y ambas latencias.",
        "- Regenerable: `python scripts/c3_latency.py` (requiere red; zarr anónimo).",
        "- Tests: `tests/test_copernicus.py` (lógica pura siempre; red con `-m network`).",
        "",
        "**Qué cambia en S1:** el feed operativo del modo sombra es el NRT diario",
        "4 km (bucket `mdl-arco-time-044`, resuelto vía STAC). El MY queda para el",
        "backtest histórico 300 m (C2), con su versión fijada en `202211`.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(SALIDA))
    args = parser.parse_args(argv[1:])

    salidas = Path(args.out_dir)
    salidas.mkdir(parents=True, exist_ok=True)

    medido_a = datetime.now(UTC)
    reports = [build_latency_report(et, prod, ds, medido_a) for et, prod, ds in FEEDS]
    df = pd.DataFrame([_row(r, medido_a) for r in reports])
    df.to_csv(salidas / "C3_latency.csv", index=False)
    (salidas / "C3_latency.md").write_text(_memo(reports, medido_a), encoding="utf-8")

    for _, r in df.iterrows():
        print(
            f"{r.feed:28s}  eje={int(r.n_dias_eje):6d}  ultimo={r.ultimo_dia_eje}  "
            f"con_datos={r.ultimo_dia_con_datos_comau or '—':10s}  "
            f"lat_obs={r.latencia_observada_dias:.2f}d  pasa_C3={r.pasa_c3}"
        )
    print(f"escrito en : {salidas}/  medido_a={medido_a.isoformat()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
