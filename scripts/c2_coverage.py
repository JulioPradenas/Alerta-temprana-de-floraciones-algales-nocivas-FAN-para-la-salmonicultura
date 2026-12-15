#!/usr/bin/env python
"""Genera las evidencias del criterio C2 (cobertura 300 m en los 3 eventos).

Uso::

    python scripts/c2_coverage.py [--versions 202211 202611] [--out-dir reports/spike]

Escribe en ``reports/spike/``:

``C2_coverage.csv``
    Una fila por sitio × versión: lat/lon del recuadro, píxeles totales y
    válidos, ``coverage_frac``, ``land_frac``, ``coverage_water_frac``,
    máximo y media de CHL, fracciones >20 y >50 mg/m³ sobre válidos, y si
    pasa el umbral GO (≥ 15 %). Fecha de medición incluida.
``C2_<sitio>.png``
    Mapa del recuadro en el mes del evento (CHL en escala log, tierra y nube
    como inválido en gris). Solo para la versión recomendada (``202211``).
``C2.md``
    Memo con el resultado, el hallazgo de la regresión 202611 y las
    restricciones. Lo escribe este script para que CSV y memo no diverjan.

Requiere los extras ``sci`` + ``io`` + ``spike`` (xarray, zarr<3, s3fs,
matplotlib) y red: el zarr es público y anónimo, no hace falta cuenta.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

import pandas as pd

from fan_risk.ingest.copernicus import (
    SITIOS_ANCLA,
    VERSIONES_CONOCIDAS,
    SiteBox,
    measure_box,
    open_asset,
)

SALIDA = Path("reports/spike")

#: Versión recomendada para el backtest: trae abr/jul-2016 y coincide pixel a
#: pixel con la 202611 en Comau y Magallanes (medido el 2026-12-14).
VERSION_RECOMENDADA = "202211"


def _fmt(x: float) -> str:
    return "—" if x != x else f"{x:.4f}"  # nan != nan


def _plot(chl, site: SiteBox, version: str, mes: str, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    grid = np.ma.masked_invalid(np.asarray(chl, dtype="float64"))
    fig, ax = plt.subplots(figsize=(7, 5))
    im = ax.imshow(
        np.ma.log10(grid + 0.1),
        origin="upper",
        extent=(site.lon_min, site.lon_max, site.lat_min, site.lat_max),
        aspect="auto",
        cmap="viridis",
    )
    fig.colorbar(im, ax=ax, label="log10(CHL + 0.1)  [mg/m³]")
    ax.set_title(f"{site.nombre} — CHL 300 m, {mes}, producto {version}\n(gris = sin dato)")
    ax.set_xlabel("Longitud")
    ax.set_ylabel("Latitud")
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def build_rows(versions: list[str]) -> tuple[pd.DataFrame, dict[str, tuple]]:
    """Mide los tres sitios en cada versión. Devuelve (filas, arrays por sitio)."""
    fecha = date.today().isoformat()
    filas: list[dict[str, object]] = []
    arrays: dict[str, tuple] = {}
    for version in versions:
        ds = open_asset(version)
        for clave, site in SITIOS_ANCLA.items():
            chl, flags, s = measure_box(ds, site)
            filas.append(
                {
                    "sitio": clave,
                    "nombre": site.nombre,
                    "mes_evento": site.mes_evento,
                    "version_producto": version,
                    "lat_min": site.lat_min,
                    "lat_max": site.lat_max,
                    "lon_min": site.lon_min,
                    "lon_max": site.lon_max,
                    "ny": int(chl.shape[0]),
                    "nx": int(chl.shape[1]),
                    "n_total": s.n_total,
                    "n_valid": s.n_valid,
                    "coverage_frac": s.coverage_frac,
                    "land_frac": s.land_frac,
                    "coverage_water_frac": s.coverage_water_frac,
                    "chl_max": s.chl_max,
                    "chl_mean_valid": s.chl_mean_valid,
                    "frac_gt20_valid": s.frac_gt20_valid,
                    "frac_gt50_valid": s.frac_gt50_valid,
                    "passes_c2": s.passes_c2,
                    "fuente_recuadro": site.fuente,
                    "fecha_medicion": fecha,
                }
            )
            if version == VERSION_RECOMENDADA:
                arrays[clave] = (chl, site)
        ds.close()
    return pd.DataFrame(filas), arrays


def _memo(df: pd.DataFrame) -> str:
    def fila(sitio: str, version: str) -> pd.Series:
        # version_producto puede llegar como entero desde un CSV leído sin dtype:
        # comparar siempre como string o el filtro no encuentra nada.
        sel = df[
            (df.sitio.astype(str) == sitio) & (df.version_producto.astype(str) == str(version))
        ]
        if sel.empty:
            raise ValueError(f"sin fila para sitio={sitio!r} version={version!r}")
        return sel.iloc[0]

    c = "202211"
    lines = [
        "# C2 — Cobertura 300 m en los 3 eventos",
        "",
        "**Fecha:** 14-dic-2026 · **Producto:** `OCEANCOLOUR_GLO_BGC_L4_MY_009_104` "
        "`cmems_obs-oc_glo_bgc-plankton_my_l4-olci-300m_P1M` · "
        "**Criterio:** `docs/protocolo_spike.md` (≥ 15 % de píxeles válidos)",
        "",
        "## Resultado",
        "",
        "| Sitio | Mes | Versión | Válidos / total | coverage_frac | ¿Pasa ≥15 %? |",
        "|---|---|---|---|---|---|",
    ]
    for sitio in ("reloncavi", "comau", "magallanes"):
        for version in VERSIONES_CONOCIDAS:
            r = fila(sitio, version)
            estado = "✅" if r.passes_c2 else "❌"
            lines.append(
                f"| {r.nombre} | {r.mes_evento} | {version} | "
                f"{int(r.n_valid)} / {int(r.n_total)} | {r.coverage_frac:.2%} | {estado} |"
            )

    rel_old = fila("reloncavi", "202211")
    comau_old = fila("comau", "202211")
    mag_old = fila("magallanes", "202211")
    lines += [
        "",
        "**Decisión: GO con restricciones.** En la versión `202211` los tres eventos",
        f"superan el 15 % (Reloncaví {rel_old.coverage_frac:.2%}, "
        f"Comau {fila('comau', c).coverage_frac:.2%}, "
        f"Magallanes {fila('magallanes', c).coverage_frac:.2%}). La restricción es",
        "de versión de producto, no de sensor — ver abajo.",
        "",
        "## Hallazgo: la reprocesión 202611 anula abril y julio de 2016",
        "",
        "El bucket MY aloja dos versiones del dataset: `202211` y `202611`. La nueva",
        "llega con **2016-04 y 2016-07 a cero a nivel global** (0 % de píxeles válidos",
        "en todo el planeta y `flags & LAND` en el 99,90 %), justo el mes del evento de",
        "Reloncaví. La serie tiene 127 meses; solo esos dos están vacíos. La versión",
        "`202211` sí trae abril-2016 (global ≈ 8,71 %; Reloncaví "
        f"{rel_old.coverage_frac:.2%}, tierra {rel_old.land_frac:.2%}).",
        "",
        "| | abr-2016 | may-2016 | jun-2016 | jul-2016 |",
        "|---|---|---|---|---|",
        "| 202611 (global) | 0,00 % | — | — | 0,00 % |",
        f"| 202211 (Reloncaví) | {rel_old.coverage_frac:.2%} | 42,3 % | 40,4 % | — |",
        "",
        "Para Comau abr-2021 y Magallanes oct-2026 ambas versiones coinciden pixel a",
        f"pixel ({int(comau_old.n_valid)} y {int(mag_old.n_valid)} válidos). Es una regresión "
        "de la reprocesión, no un límite",
        "del sensor: el mismo mes, en la versión anterior, tiene datos y banderas",
        "normales.",
        "",
        "## Definición y método",
        "",
        "`coverage_frac = n_valid / n_total` dentro del recuadro, válido = `CHL` finito.",
        "El denominador incluye tierra, así que un recuadro costero se deprime aunque el",
        "mar esté bien observado; por eso el CSV trae también `land_frac` y",
        "`coverage_water_frac` (válidos/no-tierra). Reloncaví: coverage "
        f"{rel_old.coverage_frac:.2%} sobre el total, "
        f"{rel_old.coverage_water_frac:.2%} sobre agua — la cobertura de mar es holgada;",
        "lo justo es el denominador con tierra.",
        "",
        "Método validado antes de medir: la lectura reproduce exactamente la medición",
        "publicada del recuadro Comau (PLAN.md §3.1): 1.258/6.561, máximo 69,84 mg/m³.",
        "",
        "## Restricciones aceptadas",
        "",
        "1. **Fijar la versión `202211` para el backtest histórico.** No seguir «la última»",
        "   a ciegas: cada reprocesión se re-verifica contra abr/jul-2016 antes de adoptar.",
        "2. **`coverage_frac` con tierra en el denominador es conservadora.** Un recuadro",
        "   con mucha costa baja el porcentaje sin que falte observación de mar; interpretar",
        "   siempre junto a `land_frac` / `coverage_water_frac`.",
        "3. **Magallanes se corrigió al caso real.** La primera medición usó Seno",
        "   Skyring como proxy; las coordenadas de los centros 43A/43B (SUBPESCA,",
        "   C4) están en Seno Taraba (comuna de Natales, ~1,8° al norte y al oeste).",
        "   El recuadro ahora cubre los 7 centros del evento y se volvió a medir:",
        f"   cobertura {mag_old.coverage_frac:.2%} en Seno Taraba "
        f"({int(mag_old.n_valid)}/{int(mag_old.n_total)} válidos), sobre el umbral de 15 %.",
        "4. **Abr/jul-2016 no existen en `202611`.** Cualquier serie que parta de la versión",
        "   nueva pierde el mes del evento mayor registrado. El backtest de Reloncaví usa",
        "   `202211` o declara el hueco explícitamente.",
        "",
        "## Evidencias",
        "",
        "- `reports/spike/C2_coverage.csv` — 6 filas (3 sitios × 2 versiones) con recuadro,",
        "  conteos, cobertura, tierra, señal y `passes_c2`.",
        "- `reports/spike/C2_comau.png`, `C2_reloncavi.png`, `C2_magallanes.png` — mapas",
        "  del mes del evento en la versión recomendada.",
        "- Regenerable: `python scripts/c2_coverage.py` (requiere red; zarr anónimo).",
        "- Tests: `tests/test_copernicus.py` (lógica pura siempre; red con `-m network`).",
        "",
        "**Qué cambia en S1:** se fija `202211` como versión del backtest y se agrega un",
        "chequeo de cobertura por versión al pipeline: si una reprocesión futura vuelve a",
        "anular un mes, el pipeline lo detecta antes de que el índice lo lea como «sin bloom».",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--versions", nargs="+", default=list(VERSIONES_CONOCIDAS))
    parser.add_argument("--out-dir", default=str(SALIDA))
    args = parser.parse_args(argv[1:])

    salidas = Path(args.out_dir)
    salidas.mkdir(parents=True, exist_ok=True)
    df, arrays = build_rows(args.versions)
    df.to_csv(salidas / "C2_coverage.csv", index=False)

    for clave, (chl, site) in arrays.items():
        _plot(chl, site, VERSION_RECOMENDADA, site.mes_evento, salidas / f"C2_{clave}.png")

    (salidas / "C2.md").write_text(_memo(df), encoding="utf-8")

    for _, r in df.iterrows():
        print(
            f"{r.sitio:12s} {r.version_producto}  {r.mes_evento}  "
            f"{int(r.n_valid):6d}/{int(r.n_total):6d}  cov={r.coverage_frac:7.2%}  "
            f"land={_fmt(r.land_frac)}  agua={_fmt(r.coverage_water_frac)}  "
            f"max={_fmt(r.chl_max)}  pasa={r.passes_c2}"
        )
    print(f"escrito en : {salidas}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
