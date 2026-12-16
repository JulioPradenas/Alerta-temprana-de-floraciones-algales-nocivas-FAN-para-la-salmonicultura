#!/usr/bin/env python
"""Genera el reporte descriptivo del registro prospectivo 2026–27.

Lee el log semanal y, si existe, la tabla de eventos oficiales revisados. No
ajusta umbrales ni imputa datos; todas las métricas son descriptivas.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

import pandas as pd

STRONG = {"anomalia_fuerte", "anomalia_fuerte_sostenida"}
MODERATE_PLUS = STRONG | {"anomalia_moderada"}
OUTCOME_COLS = [
    "event_id",
    "fecha_reporte",
    "fecha_evento",
    "acs",
    "centros_afectados",
    "fuente_url",
    "cita_verificada",
    "revision_humana",
    "notas",
]


def _read_outcomes(path: Path) -> pd.DataFrame:
    if not path.exists() or path.stat().st_size == 0:
        return pd.DataFrame(columns=OUTCOME_COLS)
    data = pd.read_csv(path)
    if data.empty:
        return data
    for col in ("fecha_reporte", "fecha_evento"):
        if col in data.columns:
            data[col] = pd.to_datetime(data[col], errors="coerce")
    if "revision_humana" in data.columns:
        data = data[data["revision_humana"].astype(str).str.lower().isin(["true", "1", "si", "sí"])]
    return data


def _strong_runs(log: pd.DataFrame) -> list[int]:
    runs: list[int] = []
    for _, group in log.sort_values(["site_key", "emision"]).groupby("site_key", sort=False):
        current = 0
        for estado in group["estado"]:
            if estado in STRONG:
                current += 1
            elif current:
                runs.append(current)
                current = 0
        if current:
            runs.append(current)
    return runs


def _event_metrics(log: pd.DataFrame, outcomes: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    if outcomes.empty:
        return pd.DataFrame(), ""
    rows = []
    for event in outcomes.itertuples(index=False):
        fecha = getattr(event, "fecha_evento", pd.NaT)
        if pd.isna(fecha):
            fecha = getattr(event, "fecha_reporte", pd.NaT)
        if pd.isna(fecha):
            continue
        acs = str(getattr(event, "acs", "")).strip()
        sub = log[(log["acs"].astype(str) == acs) & (log["emision"] <= fecha)]
        if sub.empty:
            rows.append(
                {
                    "event_id": getattr(event, "event_id", ""),
                    "acs": acs,
                    "fecha_evento": fecha.date().isoformat(),
                    "emision_concurrente": "—",
                    "senal_fuerte": "sin emisión",
                    "senal_moderada": "sin emisión",
                }
            )
            continue
        emision = sub["emision"].max()
        sub = sub[sub["emision"] == emision]
        rows.append(
            {
                "event_id": getattr(event, "event_id", ""),
                "acs": acs,
                "fecha_evento": fecha.date().isoformat(),
                "emision_concurrente": emision.date().isoformat(),
                "senal_fuerte": "sí" if sub["estado"].isin(STRONG).any() else "no",
                "senal_moderada": "sí" if sub["estado"].isin(MODERATE_PLUS).any() else "no",
            }
        )
    return pd.DataFrame(rows), ""


def _signals_without_report(log: pd.DataFrame, outcomes: pd.DataFrame) -> tuple[int, int] | None:
    """(señales fuertes, ACS-semanas sin reporte oficial en ±7 días)."""
    if outcomes.empty:
        return None
    events: list[tuple[str, pd.Timestamp]] = []
    for event in outcomes.itertuples(index=False):
        fecha = getattr(event, "fecha_evento", pd.NaT)
        if pd.isna(fecha):
            fecha = getattr(event, "fecha_reporte", pd.NaT)
        if pd.isna(fecha):
            continue
        events.append((str(getattr(event, "acs", "")).strip(), pd.Timestamp(fecha)))
    acs_weeks = (
        log.groupby(["emision", "acs"], as_index=False)
        .agg(any_strong=("estado", lambda s: s.isin(STRONG).any()))
        .copy()
    )
    if acs_weeks.empty:
        return (0, 0)

    def sin_reporte(row: pd.Series) -> bool:
        emision = pd.Timestamp(row["emision"])
        return not any(
            acs == row["acs"] and abs((emision - fecha).days) <= 7 for acs, fecha in events
        )

    acs_weeks["sin_reporte"] = acs_weeks.apply(sin_reporte, axis=1)
    subset = acs_weeks.loc[acs_weeks["sin_reporte"]]
    return int(subset["any_strong"].sum()), int(len(subset))


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", default="reports/prospective/prospective-log-2026-27.csv")
    parser.add_argument("--out", default="reports/prospective/estado.md")
    parser.add_argument("--outcomes", default="reports/prospective/eventos_oficiales.csv")
    parser.add_argument("--protocol", default="docs/protocolo_prospectivo.md")
    args = parser.parse_args(argv[1:])

    log_path = Path(args.log)
    log = pd.read_csv(log_path) if log_path.exists() and log_path.stat().st_size else pd.DataFrame()
    if not log.empty:
        log["emision"] = pd.to_datetime(log["emision"])
        log["site_key"] = log["site_key"].astype(str)
    outcomes = _read_outcomes(Path(args.outcomes))
    protocol_sha = hashlib.sha256(Path(args.protocol).read_bytes()).hexdigest()[:12]
    lines = [
        "# Registro prospectivo 2026–27 — estado",
        "",
        f"**Pre-registro:** `docs/protocolo_prospectivo.md` · SHA-256 `{protocol_sha}…` · "
        "**Inicio:** 2026-12-21 · **Cierre tentativo:** 2027-05-31.",
        "",
        "> El registro evalúa un **nowcast concurrente**. No es una alerta temprana, no ajusta "
        "umbrales y no implica que la ausencia de un reporte oficial sea ausencia de evento.",
        "",
    ]
    if log.empty:
        lines += [
            "## Estado",
            "",
            "Aún no hay emisiones prospectivas registradas (la primera es la del **2026-12-21**). "
            "La emisión 2026-12-14 es línea base y no se incluye.",
            "",
        ]
    else:
        n = len(log)
        valid = int(log["z_chl"].notna().sum())
        emissions = log.groupby("emision").agg(sitios=("site_key", "nunique")).reset_index()
        coverage = valid / n if n else 0.0
        freshness = (log["emision"] - pd.to_datetime(log["cutoff_chl_4km"])).dt.days
        states = log["estado"].value_counts()
        transitions = 0
        total_pairs = 0
        for _, group in log.sort_values(["site_key", "emision"]).groupby("site_key", sort=False):
            values = group["estado"].tolist()
            total_pairs += max(0, len(values) - 1)
            transitions += sum(a != b for a, b in zip(values, values[1:], strict=False))
        runs = _strong_runs(log)
        lines += [
            "## Cobertura y frescura",
            "",
            f"- Emisiones registradas: **{emissions.shape[0]}** ({emissions['emision'].min().date()} → "
            f"{emissions['emision'].max().date()}).",
            f"- Sitio-semanas: **{n}**; con `z_chl` válido: **{valid}/{n} ({coverage:.1%})**.",
            f"- Corte NRT: mediana de **{freshness.median():.1f} días** antes de la emisión.",
            f"- Sitios por emisión: {', '.join(str(int(x)) for x in emissions['sitios'])}.",
            "",
            "## Estados y estabilidad",
            "",
            "| Estado | Sitio-semanas |",
            "|---|---:|",
        ]
        for state, count in states.items():
            lines.append(f"| `{state}` | {int(count)} |")
        lines += [
            "",
            f"- Transiciones de estado: **{transitions}** sobre {total_pairs} pares consecutivos.",
            f"- Rachas de anomalía fuerte: **{len(runs)}**; mediana de duración "
            f"**{pd.Series(runs).median() if runs else 0:g}** emisiones; máxima "
            f"**{max(runs) if runs else 0}**.",
            "",
        ]
    events_table, _ = _event_metrics(log, outcomes) if not log.empty else (pd.DataFrame(), "")
    lines += ["## Desenlaces oficiales", ""]
    if outcomes.empty:
        lines += [
            "Sin eventos etiquetados en `eventos_oficiales.csv`. No se calcula sensibilidad "
            "concurrente ni tasa de señales sin reporte. Las etiquetas deben agregarse con "
            "URL, fecha, ACS y cita; un reporte ausente no se trata como negativo.",
            "",
        ]
    else:
        lines += [
            f"Eventos revisados: **{len(outcomes)}**. La sensibilidad concurrente se calcula "
            "con la última emisión ≤ fecha del evento; cada fila muestra el resultado.",
            "",
        ]
        if not events_table.empty:
            lines += [
                "| Evento | ACS | Fecha | Emisión concurrente | Señal fuerte | Señal moderada+ |",
                "|---|---|---|---|---|---|",
            ]
            for row in events_table.itertuples(index=False):
                lines.append(
                    f"| {row.event_id} | {row.acs} | {row.fecha_evento} | "
                    f"{row.emision_concurrente} | {row.senal_fuerte} | {row.senal_moderada} |"
                )
            lines.append("")
        proxy = _signals_without_report(log, outcomes)
        if proxy is not None:
            n_signal, n_acs_weeks = proxy
            rate = n_signal / n_acs_weeks if n_acs_weeks else float("nan")
            lines += [
                f"Proxy de falsos positivos: **{n_signal}/{n_acs_weeks}** ACS-semanas sin "
                f"reporte oficial en ±7 días con señal fuerte "
                f"({rate:.1%}). Un reporte ausente no es prueba negativa.",
                "",
            ]
    lines += [
        "## Cómo se actualiza",
        "",
        "`scripts/record_prospective_log.py` agrega una fila por sitio y emisión a "
        "`prospective-log-2026-27.csv` en el release de datos; el workflow semanal lo "
        "descarga, añade la emisión y lo vuelve a publicar. El protocolo y las métricas "
        "están en `docs/protocolo_prospectivo.md`.",
        "",
    ]
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("\n".join(lines), encoding="utf-8")
    print(f"prospectivo: reporte -> {args.out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
