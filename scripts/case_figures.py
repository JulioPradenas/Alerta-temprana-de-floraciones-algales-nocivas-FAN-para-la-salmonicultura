#!/usr/bin/env python
"""Figuras de los casos Comau 2021 y Reloncaví 2016 (S3, E3.4/E3.5).

Lee las tablas de anomalía generadas por ``scripts/build_signal.py`` y compara
la señal mensual 300 m con la señal semanal 4 km. Requiere ``matplotlib``
(extra ``spike``)::

    pip install -e ".[spike]"
    MPLCONFIGDIR=/tmp/mplcache PYTHONPATH=src python scripts/case_figures.py
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

EVENTOS = {
    "comau_2021": {
        "titulo": "Comau 2021 — anomalía de clorofila",
        "inicio": "2020-10-01",
        "fin": "2021-09-30",
        "evento": "2021-04-01",
        "evento_fin": "2021-04-30",
    },
    "reloncavi_2016": {
        "titulo": "Reloncaví 2016 — anomalía de clorofila",
        "inicio": "2016-01-01",
        "fin": "2016-12-31",
        "evento": "2016-04-01",
        "evento_fin": "2016-04-30",
    },
}


def _estilo(rol: str) -> dict:
    return {
        "linestyle": "-" if rol == "caso" else "--",
        "linewidth": 1.8 if rol == "caso" else 1.2,
        "alpha": 0.9 if rol == "caso" else 0.7,
    }


def figura(evento: str, mensual: pd.DataFrame, semanal: pd.DataFrame, out: Path) -> None:
    cfg = EVENTOS[evento]
    m = mensual[(mensual["evento"] == evento)]
    s = semanal[(semanal["evento"] == evento)]
    m = m[m["month_start"].between(cfg["inicio"], cfg["fin"])]
    s = s[s["week_start"].between(cfg["inicio"], cfg["fin"])]

    fig, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    for ax, datos, fecha, valor, titulo in [
        (axes[0], m, "month_start", "z", "300 m mensual (z robusta)"),
        (axes[1], s, "week_start", "z_median", "4 km semanal (mediana de z diario)"),
    ]:
        for site, grupo in datos.groupby("site_key", sort=False):
            rol = str(grupo["rol"].iloc[0])
            ax.plot(
                grupo[fecha],
                grupo[valor],
                label=f"{site} ({rol})",
                **_estilo(rol),
            )
        ax.axvspan(
            pd.Timestamp(cfg["evento"]),
            pd.Timestamp(cfg["evento_fin"]),
            color="tab:red",
            alpha=0.12,
            label="mes de evento",
        )
        ax.axhline(2, color="tab:red", linestyle=":", linewidth=1)
        ax.axhline(0, color="grey", linewidth=0.6)
        ax.set_ylabel("z")
        ax.set_title(titulo)
        ax.grid(alpha=0.2)

    axes[0].legend(ncol=4, fontsize=7, loc="upper left")
    axes[1].set_xlabel("fecha")
    fig.suptitle(cfg["titulo"])
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=160)
    plt.close(fig)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--monthly", default="data/processed/fact_anomaly_site_month.parquet")
    parser.add_argument("--weekly", default="data/processed/fact_anomaly_site_week.parquet")
    parser.add_argument("--out-dir", default="reports/s3")
    args = parser.parse_args(argv[1:])

    mensual = pd.read_parquet(args.monthly)
    semanal = pd.read_parquet(args.weekly)
    out_dir = Path(args.out_dir)
    for evento in EVENTOS:
        destino = out_dir / f"{evento}_senal.png"
        figura(evento, mensual, semanal, destino)
        print(f"{evento}: {destino}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(__import__("sys").argv))
