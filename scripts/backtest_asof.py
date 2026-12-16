#!/usr/bin/env python
"""Backtest as-of del índice v0 (S4, E4.1–E4.3).

Reconstruye features semanales con la latencia de cada producto y una
climatología que solo usa años anteriores (sin fuga temporal), aplica el índice
v0 y evalúa los tres eventos de C4. No es una validación prospectiva: el
resultado es retrospectivo y debe leerse como estudio de casos.

Uso::

    PYTHONPATH=src .venv/bin/python scripts/backtest_asof.py
    PYTHONPATH=src .venv/bin/python scripts/backtest_asof.py \
        --chl-history data/processed/fact_site_day_4km_2011_2015.parquet
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import yaml

from fan_risk.eval.asof import asof_feature_table, weekly_issue_dates
from fan_risk.eval.metrics import (
    alert_flags,
    event_rule_metrics,
    rule_summary,
    sensitivity_table,
)
from fan_risk.features.site_series import site_metadata
from fan_risk.index import add_risk_index, cargar_config


def _cargar_yaml(path: str) -> dict:
    with Path(path).open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chl-4km", default="data/processed/fact_site_day_4km.parquet")
    parser.add_argument(
        "--chl-history",
        default=None,
        help="serie sitio-día 4 km anterior a 2016 (p. ej. fact_site_day_4km_2011_2015.parquet)",
    )
    parser.add_argument("--era5-daily", default="data/processed/fact_atmosfera_site_day.parquet")
    parser.add_argument("--physical-daily", default="data/processed/fact_physical_site_day.parquet")
    parser.add_argument("--sites", default="reports/spike/C4_sites.csv")
    parser.add_argument("--config", default="config/asof_v0.yaml")
    parser.add_argument("--index-config", default="config/index_v0.yaml")
    parser.add_argument("--out-dir", default="data/processed")
    parser.add_argument("--reports-dir", default="reports")
    args = parser.parse_args(argv[1:])

    cfg = _cargar_yaml(args.config)
    idx_cfg = cargar_config(args.index_config)
    sites = site_metadata(pd.read_csv(args.sites))
    issues = weekly_issue_dates(
        cfg["issue_period"][0], cfg["issue_period"][1], weekday=int(cfg["issue_weekday"])
    )
    chl = pd.read_parquet(args.chl_4km)
    if args.chl_history:
        historia = pd.read_parquet(args.chl_history)
        chl = (
            pd.concat([historia, chl], ignore_index=True)
            .drop_duplicates(["site_key", "date"])
            .sort_values(["site_key", "date"], kind="stable")
        )
    elif pd.Timestamp(cfg["issue_period"][0]).year == 2016:
        print(
            "AVISO: sin --chl-history; 2016 no tendrá línea base as-of y Reloncaví 2016 "
            "quedará no evaluable.",
            flush=True,
        )
    era5 = pd.read_parquet(args.era5_daily)
    physical = pd.read_parquet(args.physical_daily)

    features = asof_feature_table(
        chl,
        era5,
        physical,
        sites,
        issues,
        latency_chl=int(cfg["latency_days"]["chl_4km"]),
        latency_era5=int(cfg["latency_days"]["era5"]),
        latency_physical=int(cfg["latency_days"]["physical"]),
        window_days=int(cfg["window_days"]),
    )
    scored = add_risk_index(features, idx_cfg)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    features_path = out_dir / "backtest_asof_site_week.parquet"
    scored.to_parquet(features_path, index=False)

    evaluable = scored["risk_level"] != "sin_dato"
    events = cfg["events"]
    lead_window = tuple(int(x) for x in cfg["lead_window_days"])
    load_period = tuple(cfg["load_period"])
    exclusion_days = int(cfg["event_exclusion_days"])

    alerta_v0 = scored["risk_level"].eq("alerta")
    senal_v0 = scored["risk_level"].isin(["alerta", "vigilancia"])
    alerta_chl = alert_flags(
        scored,
        z_threshold=float(idx_cfg["chl"]["alerta_threshold"]),
        persistence_weeks=int(idx_cfg["chl"]["alerta_persistence_weeks"]),
        coverage_min=float(idx_cfg["coverage_min"]),
    )
    senal_chl = (
        scored["z_chl"].notna()
        & scored["coverage_frac"].notna()
        & (scored["coverage_frac"] >= float(idx_cfg["coverage_min"]))
        & (scored["z_chl"] >= float(idx_cfg["chl"]["vigilancia_threshold"]))
    )

    reglas: list[tuple[str, pd.Series, pd.Series]] = [
        ("indice_v0_alerta", alerta_v0, evaluable),
        ("indice_v0_senal", senal_v0, evaluable),
        ("clorofila_sola_alerta", alerta_chl, evaluable),
        ("clorofila_sola_senal", senal_chl, evaluable),
    ]
    for nombre, ind in idx_cfg["precursores"]["indicators"].items():
        variable = ind["variable"]
        if ind["direction"] == "high":
            cond = scored[variable] >= float(ind["threshold"])
        else:
            cond = scored[variable] <= float(ind["threshold"])
        cond = cond.fillna(False) & evaluable
        reglas.append(
            (
                f"precursor_{nombre}",
                cond,
                evaluable & scored[variable].notna(),
            )
        )

    filas_reglas: list[dict] = []
    for nombre, flags, evaluable_regla in reglas:
        # El alerta v0 ya se define solo con CHL; se verifica la identidad.
        if nombre == "clorofila_sola_alerta" and not alerta_v0.equals(alerta_chl):
            raise AssertionError("alerta v0 y baseline clorofila difieren")
        res = rule_summary(
            scored,
            events,
            flags,
            evaluable_regla,
            load_period=load_period,
            exclusion_days=exclusion_days,
            lead_window=lead_window,
            rule=nombre,
        )
        filas_reglas.append({k: v for k, v in res.items() if k != "eventos"})

    eventos_v0 = event_rule_metrics(scored, events, alerta_v0, evaluable, lead_window=lead_window)
    sensibilidad = sensitivity_table(
        scored,
        events,
        z_thresholds=[float(x) for x in cfg["sensitivity"]["z_thresholds"]],
        persistences=[int(x) for x in cfg["sensitivity"]["persistences"]],
        coverage_min=float(idx_cfg["coverage_min"]),
        load_period=load_period,
        exclusion_days=exclusion_days,
        lead_window=lead_window,
    )

    reports = Path(args.reports_dir)
    reports.mkdir(parents=True, exist_ok=True)
    eventos_csv = reports / "backtest_asof_eventos.csv"
    reglas_csv = reports / "backtest_asof_reglas.csv"
    sens_csv = reports / "backtest_asof_sensibilidad.csv"
    eventos_v0.to_csv(eventos_csv, index=False)
    pd.DataFrame(filas_reglas).to_csv(reglas_csv, index=False)
    sensibilidad.to_csv(sens_csv, index=False)

    print(f"as-of features: {len(features)} filas -> {features_path}", flush=True)
    print(f"niveles: {scored['risk_level'].value_counts().to_dict()}", flush=True)
    print("eventos (alerta v0):", flush=True)
    print(eventos_v0.to_string(index=False), flush=True)
    print("reglas:", flush=True)
    print(pd.DataFrame(filas_reglas).to_string(index=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
