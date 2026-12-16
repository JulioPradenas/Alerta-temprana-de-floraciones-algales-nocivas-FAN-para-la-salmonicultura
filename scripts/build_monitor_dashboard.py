#!/usr/bin/env python
"""Genera el monitor semanal FAN y su dashboard estático (pivote S4).

El monitor es un **nowcast/observación semanal**, no una alerta temprana
validada. Lee la tabla as-of de S4, publica el último corte por sitio con sus
latencias reales y genera:

- ``reports/dashboard/index.html`` (autocontenido, sin dependencias)
- ``reports/monitor_semanal.md`` (boletín editable)
- ``data/processed/monitor_latest_site.parquet`` (último corte por sitio)

Los artefactos incluyen el SHA-256 del protocolo vigente y el resumen por ACS.
La entrada semanal recomendada es ``scripts/update_monitor_weekly.py``.

Uso::

    PYTHONPATH=src .venv/bin/python scripts/build_monitor_dashboard.py
"""

from __future__ import annotations

import argparse
import hashlib
import html
import math
import sys
from datetime import UTC, datetime
from pathlib import Path
from string import Template

import pandas as pd
import yaml

from fan_risk.features.site_series import site_metadata
from fan_risk.monitor import (
    MONITOR_COLORS,
    MONITOR_LABELS,
    MONITOR_STATES,
    latest_monitor_week,
)

EVENT_LABELS = {
    "reloncavi_2016": "Reloncaví 2016",
    "comau_2021": "Comau 2021",
    "magallanes_2026": "Magallanes 2026",
}
CASE_PALETTE = ["#1d4ed8", "#0f766e", "#7c3aed", "#b45309", "#be123c", "#0369a1", "#4d7c0f"]

CSS = """
:root { --ink:#172033; --muted:#5c667a; --line:#d9dee8; --bg:#f7f8fb; --card:#ffffff; }
* { box-sizing: border-box; }
body { margin:0; color:var(--ink); background:var(--bg);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }
main { max-width: 1180px; margin: 0 auto; padding: 28px 18px 54px; }
h1 { font-size: 1.75rem; margin: 0 0 8px; letter-spacing: -0.02em; }
h2 { font-size: 1.15rem; margin: 34px 0 12px; }
h3 { font-size: 1rem; margin: 0 0 8px; }
p { line-height: 1.55; }
.sub { color: var(--muted); max-width: 900px; }
.badge { display:inline-block; padding:6px 10px; border-radius:999px; background:#fef3c7;
  color:#7c4a03; font-weight:650; font-size:.82rem; margin:8px 0 16px; }
.warn { border-left: 5px solid #c53030; background:#fff5f5; padding:12px 16px; border-radius:8px; }
.cards { display:grid; grid-template-columns: repeat(auto-fit,minmax(170px,1fr)); gap:12px; }
.card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:14px; }
.card .k { color:var(--muted); font-size:.78rem; text-transform:uppercase; letter-spacing:.04em; }
.card .v { font-size:1.5rem; font-weight:750; margin-top:4px; }
.card .s { color:var(--muted); font-size:.82rem; margin-top:3px; }
.grid2 { display:grid; grid-template-columns: minmax(0, 1.15fr) minmax(300px, .85fr); gap:16px; }
.panel { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:16px; }
.mapwrap svg, .chart svg { width:100%; height:auto; display:block; }
.legend { display:flex; flex-wrap:wrap; gap:12px; font-size:.8rem; color:var(--muted); margin-top:10px; }
.dot { display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:5px; vertical-align:-1px; }
table { border-collapse:collapse; width:100%; font-size:.86rem; background:var(--card); }
th, td { padding:8px 7px; border-bottom:1px solid var(--line); text-align:left; vertical-align:top; }
th { color:var(--muted); font-weight:650; font-size:.76rem; text-transform:uppercase; letter-spacing:.03em; }
tr:hover td { background:#fafbff; }
.state { display:inline-block; padding:2px 7px; border-radius:999px; font-size:.76rem; font-weight:650; color:white; }
.note { font-size:.8rem; color:var(--muted); }
ul { line-height:1.6; }
.casegrid { display:grid; grid-template-columns: repeat(auto-fit,minmax(320px,1fr)); gap:16px; }
.charttitle { font-weight:700; font-size:.95rem; margin:0 0 4px; }
.footing { color:var(--muted); font-size:.8rem; margin-top:28px; border-top:1px solid var(--line); padding-top:12px; }
a { color:#1d4ed8; }
@media (max-width: 800px) { .grid2 { grid-template-columns: 1fr; } }
"""


def _fmt(value, digits: int = 2) -> str:
    if pd.isna(value):
        return "—"
    return f"{float(value):.{digits}f}"


def _pct(value) -> str:
    if pd.isna(value):
        return "—"
    return f"{float(value):.0%}"


def _sha256_file(path: str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _event_catalog(path: str) -> dict[str, dict]:
    """Lee el catálogo revisado de eventos; si falta, el dashboard sigue funcionando."""
    try:
        if not Path(path).exists():
            return {}
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        return {str(e["event_id"]): e for e in data.get("events", [])}
    except Exception:  # noqa: BLE001 - metadato opcional del dashboard
        return {}


def _latencia_medida(path: str, *, es_nrt: bool) -> float:
    """Latencia observada del CSV C3; si falta, usa el valor del protocolo."""
    default = 2.0 if es_nrt else 8.0
    try:
        data = pd.read_csv(path)
        prefijo = "NRT diario 4 km" if es_nrt else "MY diario 4 km"
        fila = data.loc[data["feed"].astype(str).str.startswith(prefijo)].iloc[0]
        return float(fila["latencia_observada_dias"])
    except Exception:  # noqa: BLE001 - evidencia opcional para el dashboard
        return default


def _max_date(path: str, col: str = "date") -> pd.Timestamp | None:
    try:
        if not Path(path).exists():
            return None
        return pd.to_datetime(pd.read_parquet(path, columns=[col])[col]).max()
    except Exception:  # noqa: BLE001 - la fuente es opcional para el dashboard
        return None


def _state_badge(estado: str) -> str:
    color = MONITOR_COLORS.get(estado, "#9ca3af")
    return f'<span class="state" style="background:{color}">{html.escape(MONITOR_LABELS[estado])}</span>'


def _latest_table(latest: pd.DataFrame) -> str:
    rows = []
    for row in latest.itertuples(index=False):
        rows.append(
            "<tr>"
            f"<td>{html.escape(str(row.site_key))}</td>"
            f"<td>{html.escape(str(row.evento))}</td>"
            f"<td>{html.escape(str(row.rol))}</td>"
            f"<td>{html.escape(str(row.acs))}</td>"
            f"<td>{_state_badge(row.estado)}</td>"
            f"<td>{_fmt(row.z_chl)}</td>"
            f"<td>{_pct(row.coverage_frac)}</td>"
            f"<td>{_fmt(row.persistencia_chl, 0)}</td>"
            f"<td>{pd.Timestamp(row.cutoff_chl_4km).date()}</td>"
            f"<td>{pd.Timestamp(row.cutoff_physical).date()}</td>"
            "</tr>"
        )
    return (
        "<table><thead><tr>"
        "<th>Centro</th><th>Evento</th><th>Rol</th><th>ACS</th><th>Estado CHL</th>"
        "<th>z CHL</th><th>Cobertura</th><th>Semanas z≥2</th>"
        "<th>Ventana CHL</th><th>Ventana física</th></tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table>"
    )


def _acs_table(latest: pd.DataFrame) -> str:
    """Resumen del último corte por evento/ACS (sin polígonos inventados)."""
    data = latest.copy()
    data["acs"] = data["acs"].fillna("—").astype(str)
    data["_moderada_mas"] = data["estado"].isin(
        ["anomalia_fuerte_sostenida", "anomalia_fuerte", "anomalia_moderada"]
    )
    grouped = (
        data.groupby(["evento", "acs"], dropna=False)
        .agg(
            sitios=("site_key", "size"),
            casos=("rol", lambda s: int((s == "caso").sum())),
            anomalia=("_moderada_mas", "sum"),
            sin_anomalia=("estado", lambda s: int((s == "sin_anomalia").sum())),
            sin_dato=("estado", lambda s: int((s == "sin_dato").sum())),
            z_max=("z_chl", "max"),
        )
        .reset_index()
        .sort_values(["evento", "acs"], kind="stable")
    )
    rows = []
    for row in grouped.itertuples(index=False):
        label = EVENT_LABELS.get(str(row.evento), str(row.evento))
        rows.append(
            "<tr>"
            f"<td>{html.escape(label)}</td>"
            f"<td>{html.escape(row.acs)}</td>"
            f"<td>{int(row.sitios)}</td>"
            f"<td>{int(row.casos)}</td>"
            f"<td>{int(row.anomalia)}</td>"
            f"<td>{int(row.sin_anomalia)}</td>"
            f"<td>{int(row.sin_dato)}</td>"
            f"<td>{_fmt(row.z_max)}</td>"
            "</tr>"
        )
    return (
        "<table><thead><tr><th>Evento / ACS</th><th>ACS</th><th>Centros</th>"
        "<th>Casos</th><th>Anomalía moderada o mayor</th><th>Sin anomalía</th>"
        "<th>Sin dato</th><th>z CHL máx.</th></tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table>"
    )


def _svg_map(latest: pd.DataFrame, width: int = 620, height: int = 390) -> str:
    d = latest.dropna(subset=["lat", "lon"]).copy()
    if d.empty:
        return "<p>Sin coordenadas disponibles.</p>"
    mean_lat = float(d["lat"].mean())
    d["xproj"] = d["lon"] * math.cos(math.radians(mean_lat))
    d["yproj"] = d["lat"]
    xmin, xmax = d["xproj"].min(), d["xproj"].max()
    ymin, ymax = d["yproj"].min(), d["yproj"].max()
    xspan = max(xmax - xmin, 1e-6)
    yspan = max(ymax - ymin, 1e-6)
    pad = 28

    def sx(v):
        return pad + (v - xmin) / xspan * (width - 2 * pad)

    def sy(v):
        return pad + (ymax - v) / yspan * (height - 2 * pad)

    parts = [
        f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Mapa de centros C4 monitoreados">',
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="10" fill="#f8fbff"/>',
        '<rect x="28" y="48" width="190" height="24" rx="4" fill="#eaf3ff" opacity=".8"/>',
        '<text x="36" y="65" font-size="11" fill="#38506d">Los Lagos</text>',
        '<rect x="28" y="300" width="190" height="24" rx="4" fill="#eaf3ff" opacity=".8"/>',
        '<text x="36" y="317" font-size="11" fill="#38506d">Magallanes</text>',
    ]
    for i, row in enumerate(d.itertuples(index=False)):
        x = sx(row.xproj) + ((i % 3) - 1) * 1.5
        y = sy(row.yproj) + ((i // 3) % 3 - 1) * 1.5
        color = MONITOR_COLORS.get(row.estado, "#9ca3af")
        tip = (
            f"{row.site_key} · {row.evento} · {row.rol} · {MONITOR_LABELS[row.estado]} "
            f"· ACS={row.acs} · z={_fmt(row.z_chl)} · cobertura={_pct(row.coverage_frac)}"
        )
        parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{color}" stroke="white" '
            f'stroke-width="1.5"><title>{html.escape(tip)}</title></circle>'
        )
    parts.append("</svg>")
    return "".join(parts)


def _case_chart(
    asof: pd.DataFrame,
    event_id: str,
    event_date: str,
    start: str,
    end: str,
    width: int = 680,
    height: int = 250,
) -> str:
    data = asof[
        (asof["evento"] == event_id)
        & (asof["week_start"].between(pd.Timestamp(start), pd.Timestamp(end)))
    ].copy()
    data["week_start"] = pd.to_datetime(data["week_start"])
    if data.empty:
        return "<p>Sin emisiones en la ventana.</p>"
    values = data["z_chl"].dropna()
    if values.empty:
        return "<p>Sin datos de CHL en la ventana.</p>"
    y_min = min(-2.0, math.floor(float(values.min()) - 0.3))
    y_max = max(3.0, math.ceil(float(values.max()) + 0.3))
    left, right, top, bottom = 38, 12, 16, 30

    def x(date: pd.Timestamp) -> float:
        return left + (date - pd.Timestamp(start)).days / max(
            1, (pd.Timestamp(end) - pd.Timestamp(start)).days
        ) * (width - left - right)

    def y(value: float) -> float:
        return top + (y_max - value) / (y_max - y_min) * (height - top - bottom)

    svg = [
        f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Serie semanal de z de CHL">',
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="10" fill="#fbfcff"/>',
    ]
    ticks = list(range(math.ceil(y_min), math.floor(y_max) + 1))
    if len(ticks) > 9:
        ticks = list(range(math.ceil(y_min / 2) * 2, math.floor(y_max) + 1, 2))
    for tick in ticks:
        yy = y(tick)
        svg.append(
            f'<line x1="{left}" y1="{yy:.1f}" x2="{width - right}" y2="{yy:.1f}" '
            'stroke="#e5e9f2" stroke-width="1"/>'
        )
        svg.append(
            f'<text x="{left - 6}" y="{yy + 4:.1f}" font-size="10" text-anchor="end" '
            f'fill="#667085">{tick}</text>'
        )
    for tick in (1, 2):
        if y_min < tick < y_max:
            yy = y(tick)
            svg.append(
                f'<line x1="{left}" y1="{yy:.1f}" x2="{width - right}" y2="{yy:.1f}" '
                'stroke="#f2a0a0" stroke-width="1" stroke-dasharray="3 4"/>'
            )
    ev_x = x(pd.Timestamp(event_date))
    svg.append(
        f'<line x1="{ev_x:.1f}" y1="{top}" x2="{ev_x:.1f}" y2="{height - bottom}" '
        'stroke="#c53030" stroke-width="1.5"/>'
    )
    svg.append(
        f'<text x="{ev_x + 4:.1f}" y="{top + 11}" font-size="10" fill="#c53030">evento</text>'
    )
    sites = sorted(data["site_key"].astype(str).unique())
    for i, site in enumerate(sites):
        group = data[data["site_key"].astype(str) == site].sort_values("week_start")
        role = str(group["rol"].iloc[0])
        color = CASE_PALETTE[i % len(CASE_PALETTE)] if role == "caso" else "#9ca3af"
        dash = "" if role == "caso" else ' stroke-dasharray="4 3"'
        path_parts: list[str] = []
        en_tramo = False
        for row in group.itertuples(index=False):
            if pd.isna(row.z_chl):
                en_tramo = False
                continue
            cmd = "L" if en_tramo else "M"
            path_parts.append(f"{cmd} {x(row.week_start):.1f} {y(float(row.z_chl)):.1f}")
            en_tramo = True
        if not path_parts:
            continue
        svg.append(
            f'<path d="{" ".join(path_parts)}" fill="none" stroke="{color}" '
            f'stroke-width="1.6"{dash}><title>{html.escape(site)} ({html.escape(role)})</title></path>'
        )
    svg.append(
        f'<text x="{left}" y="{height - 8}" font-size="10" fill="#667085">'
        f"{pd.Timestamp(start).date()}</text>"
    )
    svg.append(
        f'<text x="{width - right}" y="{height - 8}" font-size="10" text-anchor="end" '
        f'fill="#667085">{pd.Timestamp(end).date()}</text>'
    )
    svg.append("</svg>")
    return "".join(svg)


def _json_events(path: str) -> tuple[pd.DataFrame, int, int]:
    if not Path(path).exists():
        return pd.DataFrame(), 0, 0
    eventos = pd.read_csv(path)
    evaluables = eventos[eventos["evaluable"].astype(bool)]
    return eventos, len(evaluables), int(evaluables["alerta_en_ventana"].sum())


def _backtest_card(events: pd.DataFrame, n_eval: int, n_alert: int) -> str:
    rows = []
    for row in events.itertuples(index=False):
        label = EVENT_LABELS.get(str(row.evento), str(row.evento))
        lead = "—" if pd.isna(row.lead_time_dias) else f"{int(row.lead_time_dias)} d"
        rows.append(
            f"<tr><td>{html.escape(label)}</td>"
            f"<td>{'sí' if row.evaluable else 'no'}</td>"
            f"<td>{'sí' if row.alerta_en_ventana else 'no'}</td>"
            f"<td>{lead}</td></tr>"
        )
    return (
        '<div class="warn"><strong>Estudio de factibilidad (S4) — resultado negativo '
        "para alerta temprana.</strong> "
        f"En la corrida as-of, <strong>{n_alert}/{n_eval} eventos evaluables</strong> "
        "tuvieron alerta en la ventana pre-registrada de 7–14 días. "
        "El monitor de esta página describe <strong>condiciones observadas con retraso</strong>, "
        "no una alerta temprana validada. "
        '<a href="../backtest.md">Ver informe completo</a>.</div>'
        "<table><thead><tr><th>Evento</th><th>Evaluable</th><th>Alerta 7–14 d</th>"
        "<th>Lead time</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
        '<p class="note">Lectura: Magallanes 2026 mostró z_chl ≥ 2 a 11 días, pero la '
        "regla v0 exigía dos semanas consecutivas y solo emitió alerta 4 días antes. "
        "Reloncaví 2016 y Comau 2021 no mostraron alerta en la ventana. "
        "Ver <a href='../backtest.md'>reports/backtest.md</a>.</p>"
    )


def _freshness(
    latest: pd.DataFrame,
    args: argparse.Namespace,
    *,
    chl_label: str,
    chl_latency: float,
    chl_date: pd.Timestamp | None,
) -> str:
    era_date = _max_date(args.era5_daily)
    phy_date = _max_date(args.physical_daily)
    chl_ok = int(latest["z_chl"].notna().sum())
    era_ok = int(latest["wind_z"].notna().sum()) if "wind_z" in latest else 0
    phy_ok = int(latest["stratification_z"].notna().sum()) if "stratification_z" in latest else 0
    return (
        "<ul>"
        f"<li><strong>{html.escape(chl_label)}:</strong> último dato "
        f"{chl_date.date() if chl_date is not None else '—'}; "
        f"{chl_ok}/{len(latest)} sitios con z válido. Latencia medida: "
        f"{chl_latency:.2f} días.</li>"
        f"<li><strong>ERA5:</strong> último dato {era_date.date() if era_date is not None else '—'}; "
        f"{era_ok}/{len(latest)} sitios con z de viento en la ventana. Latencia modelada: 5 días.</li>"
        f"<li><strong>Física GLORYS:</strong> último dato {phy_date.date() if phy_date is not None else '—'}; "
        f"{phy_ok}/{len(latest)} sitios con z de estratificación. Latencia modelada: 60 días (supuesto).</li>"
        "</ul>"
    )


def _case_section(asof: pd.DataFrame, events_cfg: dict, catalog: dict[str, dict]) -> str:
    windows = {}
    for event_id, cfg in events_cfg.items():
        year = pd.Timestamp(cfg["date"]).year
        windows[event_id] = (f"{year}-01-01", f"{year}-12-31")
    cards = []
    for event_id, (start, end) in windows.items():
        fecha = events_cfg[event_id]["date"]
        label = EVENT_LABELS.get(event_id, event_id)
        svg = _case_chart(asof, event_id, fecha, start, end)
        info = catalog.get(event_id, {})
        ficha: list[str] = []
        if info.get("taxon"):
            ficha.append(f"taxón: {info['taxon']}")
        if info.get("region"):
            ficha.append(f"región: {info['region']}")
        if info.get("fecha_inicio") or info.get("fecha_fin"):
            ficha.append(
                f"período del catálogo: {info.get('fecha_inicio') or '—'} → "
                f"{info.get('fecha_fin') or '—'}"
            )
        if info.get("toneladas") is not None:
            ficha.append(
                f"tonelaje: {_fmt(info.get('toneladas'))} t "
                f"({info.get('definicion_toneladas') or 'sin definición'})"
            )
        ficha_txt = f" Ficha: {'; '.join(ficha)}." if ficha else ""
        cards.append(
            '<div class="panel chart">'
            f'<div class="charttitle">{html.escape(label)}</div>'
            f'<p class="note">z semanal de CHL 4 km MY (serie histórica; casos: líneas continuas; '
            f"controles: discontinuas). Fecha de evento: {fecha}.{html.escape(ficha_txt)}</p>"
            f"{svg}</div>"
        )
    return "".join(cards)


def _md_table(latest: pd.DataFrame, limit: int = 21) -> str:
    lines = [
        "| Centro | Evento | Rol | ACS | Estado CHL | z CHL | Cobertura | Semanas z≥2 |",
        "|---|---|---|---|---|---:|---:|---:|",
    ]
    for row in latest.head(limit).itertuples(index=False):
        lines.append(
            f"| {row.site_key} | {row.evento} | {row.rol} | {row.acs} | "
            f"{MONITOR_LABELS[row.estado]} | "
            f"{_fmt(row.z_chl)} | {_pct(row.coverage_frac)} | {_fmt(row.persistencia_chl, 0)} |"
        )
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asof", default="data/processed/backtest_asof_site_week.parquet")
    parser.add_argument("--sites", default="reports/spike/C4_sites.csv")
    parser.add_argument("--backtest-events", default="reports/backtest_asof_eventos.csv")
    parser.add_argument("--config", default="config/asof_v0.yaml")
    parser.add_argument("--event-catalog", default="reports/eventos/event_catalog.yaml")
    parser.add_argument("--protocol", default="docs/protocolo_monitoreo.md")
    parser.add_argument("--live-asof", default="data/processed/monitor_live_nrt_site_week.parquet")
    parser.add_argument("--latency-csv", default="reports/spike/C3_latency.csv")
    parser.add_argument("--chl-daily", default="data/processed/fact_site_day_4km.parquet")
    parser.add_argument("--era5-daily", default="data/processed/fact_atmosfera_site_day.parquet")
    parser.add_argument("--physical-daily", default="data/processed/fact_physical_site_day.parquet")
    parser.add_argument("--out-html", default="reports/dashboard/index.html")
    parser.add_argument("--out-md", default="reports/monitor_semanal.md")
    parser.add_argument("--out-data", default="data/processed/monitor_latest_site.parquet")
    args = parser.parse_args(argv[1:])

    sites = site_metadata(pd.read_csv(args.sites))
    asof = pd.read_parquet(args.asof)
    asof["week_start"] = pd.to_datetime(asof["week_start"])
    live_path = Path(args.live_asof)
    live = pd.read_parquet(live_path) if live_path.exists() else None
    if live is not None:
        live["week_start"] = pd.to_datetime(live["week_start"])
        latest = latest_monitor_week(live, sites)
        chl_label = "CHL 4 km NRT"
        chl_latency = _latencia_medida(args.latency_csv, es_nrt=True)
        chl_date = pd.to_datetime(latest["cutoff_chl_4km"]).max()
        chl_note = (
            "corte operativo con NRT 4 km; la serie histórica de casos usa MY 4 km "
            "as-of. El backtest de factibilidad sigue en MY."
        )
        chl_method = (
            f"CHL 4 km NRT para el corte operativo (latencia medida {chl_latency:.2f} d) "
            "y CHL 4 km MY para la serie histórica y el backtest (~8,96 d)."
        )
    else:
        latest = latest_monitor_week(asof, sites)
        chl_label = "CHL 4 km MY"
        chl_latency = _latencia_medida(args.latency_csv, es_nrt=False)
        chl_date = _max_date(args.chl_daily)
        chl_note = "corte con MY 4 km; sin snapshot NRT disponible para el modo operativo."
        chl_method = f"CHL 4 km MY (latencia medida {chl_latency:.2f} d; sin NRT operativo)."
    week = pd.Timestamp(latest["week_start"].iloc[0])
    Path(args.out_data).parent.mkdir(parents=True, exist_ok=True)
    latest.to_parquet(args.out_data, index=False)

    with Path(args.config).open(encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    events, n_eval, n_alert = _json_events(args.backtest_events)
    catalog = _event_catalog(args.event_catalog)
    protocol_sha = _sha256_file(args.protocol)

    counts = {state: int((latest["estado"] == state).sum()) for state in MONITOR_STATES}
    cards = "".join(
        f'<div class="card"><div class="k">{html.escape(MONITOR_LABELS[state])}</div>'
        f'<div class="v" style="color:{MONITOR_COLORS[state]}">{counts[state]}</div>'
        f'<div class="s">{state}</div></div>'
        for state in (
            "anomalia_fuerte_sostenida",
            "anomalia_fuerte",
            "anomalia_moderada",
            "sin_anomalia",
            "sin_dato",
        )
    )
    map_legend = "".join(
        f'<span><i class="dot" style="background:{MONITOR_COLORS[state]}"></i>'
        f"{html.escape(MONITOR_LABELS[state])}</span>"
        for state in (
            "anomalia_fuerte_sostenida",
            "anomalia_fuerte",
            "anomalia_moderada",
            "sin_anomalia",
            "sin_dato",
        )
    )
    backtest = _backtest_card(events, n_eval, n_alert)
    fresh = _freshness(
        latest,
        args,
        chl_label=chl_label,
        chl_latency=chl_latency,
        chl_date=chl_date,
    )
    cases = _case_section(asof, cfg["events"], catalog)
    table_html = _latest_table(latest)
    acs_html = _acs_table(latest)
    generated = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    era_date = _max_date(args.era5_daily)
    phy_date = _max_date(args.physical_daily)
    moderados = latest[
        latest["estado"].isin(["anomalia_fuerte_sostenida", "anomalia_fuerte", "anomalia_moderada"])
    ]
    if moderados.empty:
        lectura = "Ningún centro presentó anomalía moderada o mayor en el último corte."
    else:
        detalle = "; ".join(
            f"{row.site_key} ({row.evento}, {row.rol}, z={_fmt(row.z_chl)})"
            for row in moderados.itertuples(index=False)
        )
        lectura = f"Sitios con anomalía moderada o mayor: {detalle}."
    lectura += (
        " Las categorías son descriptivas y no constituyen una alerta temprana validada; "
        "el backtest as-of no cumplió el criterio de 7–14 días."
    )

    html_text = Template(
        """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Monitor semanal FAN — condiciones observadas</title>
<style>$css</style>
</head>
<body><main>
<h1>Monitor semanal FAN</h1>
<div class="badge">Monitoreo / nowcast semanal · no es alerta temprana validada</div>
<p class="sub">Corte as-of <strong>$week</strong>. Este tablero describe condiciones observadas de clorofila y su frescura en los 21 centros C4. El estudio de factibilidad S4 encontró <strong>0/3 eventos evaluables con alerta en 7–14 días</strong>: el producto se presenta como monitor semanal, no como sistema de alerta temprana. <a href="../backtest.md">Ver informe de factibilidad</a>.</p>
<p class="note">$chl_note</p>

<div class="cards">
  <div class="card"><div class="k">Centros C4</div><div class="v">$n_sites</div><div class="s">casos + controles</div></div>
  <div class="card"><div class="k">Emisión as-of</div><div class="v">$week_short</div><div class="s">corte semanal</div></div>
  <div class="card"><div class="k">$chl_label hasta</div><div class="v">$chl_short</div><div class="s">latencia medida $chl_latency d</div></div>
  <div class="card"><div class="k">Estado CHL</div><div class="v">$count_moderate</div><div class="s">sitios con anomalía moderada o mayor</div></div>
</div>

<h2>Estados del último corte</h2>
<div class="cards">$cards</div>

<div class="grid2" style="margin-top:18px">
  <div class="panel mapwrap">
    <h3>Mapa del último corte</h3>
    $map_svg
    <div class="legend">$map_legend</div>
    <p class="note">Mapa esquemático; la posición es la coordenada del centro, no un punto de navegación.</p>
  </div>
  <div>
    <div class="panel" style="margin-bottom:16px">
      <h3>Qué es este monitor</h3>
      <ul>
        <li>Barrido semanal de los 21 centros C4 con <code>z_chl</code> (anomalía de CHL 4 km).</li>
        <li>Las categorías son <strong>descriptivas</strong> (<em>sin anomalía</em>, <em>moderada</em>, <em>fuerte</em>, <em>sostenida</em>); no son una alerta operacional ni un pronóstico.</li>
        <li>Se reporta la latencia y la ventana usada; los huecos quedan <code>sin_dato</code>, sin imputación.</li>
      </ul>
    </div>
    <div class="panel">
      <h3>Frescura de las fuentes</h3>
      $fresh
      <p class="note">Última fecha con datos: CHL $chl_date; ERA5 $era_date. La emisión as-of tiene en cuenta las latencias del protocolo de monitoreo.</p>
    </div>
  </div>
</div>

<h2>Búsqueda semanal — último corte</h2>
$table_html
<p class="note">Categorías: <code>sin_anomalia</code> (z&lt;1 o sin dato de cobertura), <code>anomalia_moderada</code> (1≤z&lt;2), <code>anomalia_fuerte</code> (z≥2 en una semana), <code>anomalia_fuerte_sostenida</code> (z≥2 dos semanas). <code>sin_dato</code> incluye cobertura &lt;0,15 o z ausente. Categorías descriptivas, no alerta.</p>

<h2>Resumen por ACS — último corte</h2>
$acs_table
<p class="note">Agrupación por evento/ACS de los centros C4. Los polígonos de concesión no se dibujan en este mapa esquemático; el ACS de cada centro está en el tooltip y en la tabla.</p>

<h2>Casos históricos — fichas de evento</h2>
<div class="casegrid">$cases</div>

<h2>Estudio de factibilidad S4 — resultado negativo</h2>
$backtest

<h2>Metodología</h2>
<div class="panel">
  <p>El monitor usa la anomalía robusta semanal de clorofila 4 km (<code>z_chl</code>) del
  último corte as-of disponible y reporta la frescura de CHL, ERA5 y física. No imputa
  huecos ni emite predicciones a 7–14 días. El estado es una lectura descriptiva del
  dato observado, no una alerta operacional.</p>
  <ul>
    <li><strong>Datos:</strong> $chl_method ERA5 (5 días) y
    GLORYS/PHY (60 días, supuesto). La emisión solo usa observaciones disponibles a la
    fecha del corte.</li>
    <li><strong>Estados:</strong> <code>sin_dato</code>, <code>sin_anomalia</code>,
    <code>anomalia_moderada</code>, <code>anomalia_fuerte</code> y
    <code>anomalia_fuerte_sostenida</code>.</li>
    <li><strong>Resultado S4:</strong> 0/3 eventos evaluables con alerta en 7–14 días;
    no se ajustaron umbrales para hacerlo pasar.</li>
    <li><strong>Trazabilidad:</strong> el protocolo vigente define definiciones, latencias
    y límites; el hash se muestra abajo.</li>
  </ul>
  <p class="note">Protocolo: <a href="../../docs/protocolo_monitoreo.md">docs/protocolo_monitoreo.md</a>
  · SHA-256 <code>$protocol_sha</code> · gen. $generated.</p>
</div>

<h2>Límites y advertencia</h2>
<ul>
  <li>No es una alerta oficial ni reemplaza a IFOP, SERNAPESCA ni monitoreo in-situ.</li>
  <li>El 4 km diario no resuelve bien fiordos; el 300 m mensual llega con ~2 meses de latencia y no se usa en este barrido semanal.</li>
  <li>La física usa un supuesto de latencia de 60 días (ADR-04 no lo fija); ERA5 y física pueden quedar atrasados respecto de CHL.</li>
  <li>Con 3 eventos (2016, 2021, 2026) no hay base para afirmar precisión ni alerta temprana. La ausencia de anomalía no implica ausencia de riesgo.</li>
</ul>
<p class="footing">Generado $generated · Protocolo SHA-256 <code>$protocol_sha</code> · Fuente de datos: <code>data/processed/backtest_asof_site_week.parquet</code> · Reproducible con <code>PYTHONPATH=src .venv/bin/python scripts/build_monitor_dashboard.py</code>. Tabla semanal: <a href="../monitor_semanal.md">reports/monitor_semanal.md</a> · <a href="../prospective/estado.md">Registro prospectivo 2026–27</a>.</p>
</main></body></html>"""
    ).substitute(
        css=CSS,
        week=week.date().isoformat(),
        week_short=week.strftime("%Y-%m-%d"),
        n_sites=len(latest),
        chl_short=chl_date.strftime("%Y-%m-%d") if chl_date is not None else "—",
        chl_date=chl_date.strftime("%Y-%m-%d") if chl_date is not None else "—",
        chl_label=chl_label,
        chl_latency=f"{chl_latency:.2f}",
        chl_note=chl_note,
        chl_method=chl_method,
        era_date=era_date.strftime("%Y-%m-%d") if era_date is not None else "—",
        count_moderate=counts["anomalia_moderada"]
        + counts["anomalia_fuerte"]
        + counts["anomalia_fuerte_sostenida"],
        cards=cards,
        map_svg=_svg_map(latest),
        map_legend=map_legend,
        fresh=fresh,
        table_html=table_html,
        acs_table=acs_html,
        cases=cases,
        backtest=backtest,
        generated=generated,
        protocol_sha=protocol_sha,
    )
    out_html = Path(args.out_html)
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(html_text, encoding="utf-8")

    md = f"""# Monitor semanal FAN — emisión {week.strftime("%Y-%m-%d")}

**Tipo:** monitoreo / nowcast semanal de condiciones observadas. **No es alerta temprana validada.** El estudio de factibilidad S4 encontró {n_alert}/{n_eval} eventos evaluables con alerta en 7–14 días; ver [reports/backtest.md](backtest.md).

**Fuente CHL:** {chl_note}

**Protocolo:** [docs/protocolo_monitoreo.md](../docs/protocolo_monitoreo.md) · **SHA-256:** `{protocol_sha}` · **Generado:** {generated}.

**Corte:** {week.strftime("%Y-%m-%d")} · **{chl_label} hasta:** {chl_date.strftime("%Y-%m-%d") if chl_date is not None else "—"} · **ERA5 hasta:** {era_date.strftime("%Y-%m-%d") if era_date is not None else "—"} · **Física:** último dato {phy_date.strftime("%Y-%m-%d") if phy_date is not None else "—"}, latencia supuesta 60 días.

## Resumen

- {len(latest)} centros C4 monitorizados.
- {counts["anomalia_moderada"] + counts["anomalia_fuerte"] + counts["anomalia_fuerte_sostenida"]} sitios con anomalía moderada o mayor; {counts["sin_anomalia"]} sin anomalía; {counts["sin_dato"]} sin dato.
- Las categorías son descriptivas; no son una alerta ni un pronóstico. Los huecos no se imputan.

## Búsqueda semanal — último corte

{_md_table(latest)}

## Lectura

{lectura} El dashboard está en [reports/dashboard/index.html](dashboard/index.html).

**Registro prospectivo 2026–27:** [estado.md](prospective/estado.md).

## Metodología

El monitor usa la anomalía robusta semanal de CHL 4 km (`z_chl`) del último corte as-of disponible y reporta la frescura de CHL, ERA5 y física. No imputa huecos ni emite predicciones a 7–14 días. Los estados (`sin_dato`, `sin_anomalia`, `anomalia_moderada`, `anomalia_fuerte`, `anomalia_fuerte_sostenida`) son descriptivos; no son una alerta operacional. La emisión se genera con el protocolo hasheado arriba y se regenera con `scripts/update_monitor_weekly.py`.

## Límites

- 4 km diario no resuelve fiordos; 300 m mensual (latencia ~2 meses) queda fuera del barrido semanal.
- Física con supuesto de 60 días; no medido. ERA5/física pueden estar más atrasados que CHL.
- 2016 solo tiene línea base para CHL 4 km. La ausencia de anomalía no implica ausencia de riesgo.
- No es alerta oficial ni reemplaza a IFOP/SERNAPESCA/monitoreo in situ.

> **Disclaimer:** ejercicio independiente con datos abiertos; no es una alerta oficial ni reemplaza a IFOP, SERNAPESCA ni el monitoreo de la industria. La ausencia de anomalía no implica ausencia de riesgo. No se identifica a empresas ni centros como “en riesgo”.
"""
    Path(args.out_md).write_text(md, encoding="utf-8")
    print(f"monitor: {len(latest)} sitios; estados={counts}", flush=True)
    print(f"dashboard -> {out_html}", flush=True)
    print(f"boletín -> {args.out_md}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
