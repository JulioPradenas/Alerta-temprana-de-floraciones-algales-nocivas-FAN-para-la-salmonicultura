#!/usr/bin/env python
"""Evaluación histórica ampliada del índice v0 (pre-registro 16-dic-2026).

Sigue exactamente las reglas congeladas en `docs/protocolo_evaluacion_ampliada.md`
y `config/asof_ampliado_v0.yaml`: misma regla CHL de `alert_flags` usada en el
backtest S4, misma ventana de 7–14 días, misma latencia MY de 8 días y la misma
climatología con años previos. La regla primaria `alerta` es solo CHL; no se
amplía ERA5/GLORYS y no se evalúan precursores ni el índice completo en los
sitios nuevos.

Uso::

    PYTHONPATH=src .venv/bin/python scripts/evaluacion_ampliada.py \
        --features data/processed/backtest_asof_ampliado_chl_site_week.parquet \
        --out-dir reports/evaluacion_ampliada
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import yaml

from fan_risk.eval.metrics import alert_flags, event_rule_metrics
from fan_risk.index import cargar_config

ROOT = Path(__file__).resolve().parents[1]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _site_events(cfg: dict) -> pd.DataFrame:
    """Una fila por asignación evento→sitio; reutiliza ACS 2 para 2023/prealerta."""
    cols = ["evento", "rol", "acs", "centro"]
    orig = pd.read_csv(ROOT / cfg["sites"]["original"], dtype={"centro": str})[cols]
    amp = pd.read_csv(ROOT / cfg["sites"]["ampliado"], dtype={"centro": str})[cols]
    orig["site_key"] = orig["centro"]
    amp["site_key"] = amp["centro"]
    frames = [orig[["evento", "rol", "acs", "site_key"]], amp[["evento", "rol", "acs", "site_key"]]]
    for evento in cfg["sites"].get("reutilizar_acs2_para", []):
        fuente = cfg["events"][evento]["sitio_fuente"]
        extra = orig.loc[orig["evento"] == fuente, ["rol", "acs", "site_key"]].copy()
        extra["evento"] = evento
        frames.append(extra[["evento", "rol", "acs", "site_key"]])
    out = pd.concat(frames, ignore_index=True)
    assert not out.duplicated(["evento", "site_key"]).any()
    return out


def _excluido(
    frame: pd.DataFrame, site_events: pd.DataFrame, events: dict, exclusion_days: int
) -> pd.Series:
    """True si la sitio-semana cae a ±exclusion_days de un evento de su sitio."""
    excl = pd.Series(False, index=frame.index)
    for eid, cfg in events.items():
        sites = set(site_events.loc[site_events["evento"] == eid, "site_key"])
        fecha = pd.Timestamp(cfg["date"])
        mask = frame["site_key"].isin(sites) & frame["week_start"].between(
            fecha - pd.Timedelta(days=exclusion_days),
            fecha + pd.Timedelta(days=exclusion_days),
        )
        excl |= mask
    return excl


def _load_stats(
    features: pd.DataFrame,
    site_events: pd.DataFrame,
    events: dict,
    *,
    flag_col: str,
    scope_sites: set[str] | None = None,
    load_period: tuple[str, str],
    exclusion_days: int,
) -> dict:
    """Carga de alertas a nivel sitio-semana, sin duplicar sitios multi-evento."""
    frame = features
    if scope_sites is not None:
        frame = frame[frame["site_key"].isin(scope_sites)]
    excl = _excluido(frame, site_events, events, exclusion_days)
    en_periodo = frame["week_start"].between(
        pd.Timestamp(load_period[0]), pd.Timestamp(load_period[1])
    )
    denom = frame["evaluable"] & en_periodo & ~excl
    num = denom & frame[flag_col].fillna(False)
    return {
        "n_sitios": int(frame["site_key"].nunique()),
        "n_sitio_semana_evaluables": int(denom.sum()),
        "n_sitio_semana_alerta": int(num.sum()),
        "tasa_alerta": float(num.sum() / denom.sum()) if denom.sum() else float("nan"),
    }


def _load_acs(
    features: pd.DataFrame,
    site_events: pd.DataFrame,
    events: dict,
    *,
    load_period: tuple[str, str],
    exclusion_days: int,
) -> dict:
    """Carga auxiliar a nivel ACS-semana: cualquier sitio del ACS en alerta."""
    acs_de_sitio = (
        site_events[["site_key", "acs"]].drop_duplicates("site_key").set_index("site_key")["acs"]
    )
    frame = features.assign(acs=features["site_key"].map(acs_de_sitio))
    ag = frame.groupby(["acs", "week_start"], as_index=False).agg(
        alerta=("alerta", "any"), evaluable=("evaluable", "any")
    )
    ag["week_start"] = pd.to_datetime(ag["week_start"])
    excl = pd.Series(False, index=ag.index)
    for eid, cfg in events.items():
        acs_ev = set(site_events.loc[site_events["evento"] == eid, "acs"])
        fecha = pd.Timestamp(cfg["date"])
        excl |= ag["acs"].isin(acs_ev) & ag["week_start"].between(
            fecha - pd.Timedelta(days=exclusion_days),
            fecha + pd.Timedelta(days=exclusion_days),
        )
    en_periodo = ag["week_start"].between(
        pd.Timestamp(load_period[0]), pd.Timestamp(load_period[1])
    )
    denom = ag["evaluable"] & en_periodo & ~excl
    num = denom & ag["alerta"]
    return {
        "n_acs": int(ag["acs"].nunique()),
        "n_acs_semana_evaluables": int(denom.sum()),
        "n_acs_semana_alerta": int(num.sum()),
        "tasa_alerta": float(num.sum() / denom.sum()) if denom.sum() else float("nan"),
    }


def _z_stats(scored: pd.DataFrame, events: dict, lead_window: tuple[int, int]) -> pd.DataFrame:
    filas = []
    for eid, cfg in events.items():
        fecha = pd.Timestamp(cfg["date"])
        objetivo = scored[
            (scored["evento"] == eid)
            & scored["week_start"].between(
                fecha - pd.Timedelta(days=lead_window[1]),
                fecha - pd.Timedelta(days=lead_window[0]),
            )
            & (scored["rol"] == "caso")
        ]
        z = objetivo["z_chl"]
        filas.append(
            {
                "evento": eid,
                "z_chl_max_casos_ventana": float(z.max()) if z.notna().any() else float("nan"),
                "z_chl_mediana_casos_ventana": float(z.median())
                if z.notna().any()
                else float("nan"),
                "n_casos_con_z_en_ventana": int(
                    objetivo.loc[objetivo["evaluable"], "site_key"].nunique()
                ),
            }
        )
    return pd.DataFrame(filas)


def _cohort_summary(
    scored: pd.DataFrame,
    events: dict,
    eventos_ids: list[str],
    flags: pd.Series,
    lead_window: tuple[int, int],
) -> dict:
    sub = {e: events[e] for e in eventos_ids}
    ev = event_rule_metrics(scored, sub, flags, scored["evaluable"], lead_window=lead_window)
    ev_eval = ev[ev["evaluable"]]
    return {
        "eventos": len(eventos_ids),
        "eventos_evaluables": int(ev["evaluable"].sum()),
        "eventos_alertados": int(ev_eval["alerta_en_ventana"].sum()),
        "recall": float(ev_eval["alerta_en_ventana"].mean()) if len(ev_eval) else float("nan"),
    }


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config/asof_ampliado_v0.yaml"))
    parser.add_argument(
        "--features",
        default=str(ROOT / "data/processed/backtest_asof_ampliado_chl_site_week.parquet"),
    )
    parser.add_argument("--out-dir", default=str(ROOT / "reports/evaluacion_ampliada"))
    args = parser.parse_args(argv[1:])

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    idx_cfg = cargar_config(ROOT / "config/index_v0.yaml")
    coverage_min = float(idx_cfg["coverage_min"])
    lead_window = tuple(int(x) for x in cfg["lead_window_days"])
    exclusion_days = int(cfg["event_exclusion_days"])
    events = cfg["events"]
    primaria = list(cfg["cohorte_primaria"])
    secundaria = list(cfg["cohorte_secundaria"])
    todos9 = primaria + secundaria
    events9 = {e: events[e] for e in todos9}
    events10 = {e: events[e] for e in events}

    features = pd.read_parquet(args.features)
    features["site_key"] = features["site_key"].astype(str)
    features["week_start"] = pd.to_datetime(features["week_start"])
    features["evaluable"] = features["z_chl"].notna() & (features["coverage_frac"] >= coverage_min)
    features["alerta"] = alert_flags(
        features,
        z_threshold=float(idx_cfg["chl"]["alerta_threshold"]),
        persistence_weeks=int(idx_cfg["chl"]["alerta_persistence_weeks"]),
        coverage_min=coverage_min,
    )
    features["z2_any"] = features["evaluable"] & (features["z_chl"] >= 2.0)
    features["senal_chl"] = features["evaluable"] & (features["z_chl"] >= 1.0)

    site_events = _site_events(cfg)
    faltan = set(events) - set(site_events["evento"])
    if faltan:
        raise AssertionError(f"eventos sin sitios asignados: {sorted(faltan)}")
    scored = features.merge(
        site_events[["evento", "rol", "acs", "site_key"]],
        on="site_key",
        how="inner",
        validate="many_to_many",
    )

    # Tabla por evento (10 filas; prealerta queda etiquetada como descriptiva).
    ev10 = event_rule_metrics(
        scored, events10, scored["alerta"], scored["evaluable"], lead_window=lead_window
    )
    ev10 = ev10.merge(_z_stats(scored, events10, lead_window), on="evento", how="left")
    cohorte = {e: "primaria" for e in primaria}
    cohorte.update({e: "secundaria" for e in secundaria})
    cohorte.update({e: "descriptiva" for e in events10 if e not in cohorte})
    ev10["cohorte"] = ev10["evento"].map(cohorte)
    ev10.to_csv(Path(args.out_dir) / "eventos.csv", index=False)

    # Reglas y recall por cohorte (cohorte primaria: 6 eventos nuevos).
    reglas_filas = []
    for nombre, col in (
        ("indice_v0_alerta", "alerta"),
        ("z_chl_ge_2_sin_persistencia", "z2_any"),
        ("senal_chl_ge_1", "senal_chl"),
    ):
        for cohorte_nombre, ids in (
            ("primaria", primaria),
            ("secundaria", secundaria),
            ("total_9", todos9),
        ):
            res = _cohort_summary(scored, events9, ids, scored[col], lead_window)
            reglas_filas.append({"regla": nombre, "cohorte": cohorte_nombre, **res})
    reglas = pd.DataFrame(reglas_filas).sort_values(["regla", "cohorte"]).reset_index(drop=True)
    reglas.to_csv(Path(args.out_dir) / "reglas.csv", index=False)

    # Carga de alertas: C4 original (21), ampliado completo (156), sitios nuevos (135).
    orig_sites = set(pd.read_csv(ROOT / cfg["sites"]["original"], dtype={"centro": str})["centro"])
    nuevos_sites = set(
        pd.read_csv(ROOT / cfg["sites"]["ampliado"], dtype={"centro": str})["centro"]
    )
    todos_sites = set(features["site_key"])
    ambitos = {
        "C4_original_21": orig_sites,
        "C4_ampliado_156": todos_sites,
        "C4_ampliado_sitios_nuevos_135": nuevos_sites,
    }
    carga_filas = []
    for ambito, scope in ambitos.items():
        for nombre, col in (("alerta", "alerta"), ("senal_chl", "senal_chl")):
            stats = _load_stats(
                features,
                site_events,
                events9,
                flag_col=col,
                scope_sites=scope,
                load_period=tuple(cfg["load_period"]),
                exclusion_days=exclusion_days,
            )
            carga_filas.append({"ambito": ambito, "regla": nombre, **stats})
    carga = pd.DataFrame(carga_filas)
    carga.to_csv(Path(args.out_dir) / "carga.csv", index=False)

    acs_load = _load_acs(
        features,
        site_events,
        events9,
        load_period=tuple(cfg["load_period"]),
        exclusion_days=exclusion_days,
    )
    pd.DataFrame([{"ambito": "C4_ampliado_156", **acs_load}]).to_csv(
        Path(args.out_dir) / "carga_acs.csv", index=False
    )

    # Sensibilidad: rejilla registrada, con carga sobre los 156 sitios.
    sens_filas = []
    for z in cfg["sensitivity"]["z_thresholds"]:
        for p in cfg["sensitivity"]["persistences"]:
            flags = alert_flags(
                features,
                z_threshold=float(z),
                persistence_weeks=int(p),
                coverage_min=coverage_min,
            )
            # scored se creó por merge many-to-many (mismo sitio para varios
            # eventos): alinear las banderas por claves, no por posición.
            banderas = pd.DataFrame(
                {
                    "site_key": features["site_key"].to_numpy(),
                    "week_start": features["week_start"].to_numpy(),
                    "_flag": flags.to_numpy(),
                }
            )
            flags_scored = (
                scored[["site_key", "week_start"]]
                .merge(banderas, on=["site_key", "week_start"], how="left")["_flag"]
                .fillna(False)
                .astype(bool)
            )
            flags_scored.index = scored.index
            res = _cohort_summary(scored, events9, primaria, flags_scored, lead_window)
            f2 = features.assign(_flag=flags.to_numpy())
            load = _load_stats(
                f2,
                site_events,
                events9,
                flag_col="_flag",
                scope_sites=todos_sites,
                load_period=tuple(cfg["load_period"]),
                exclusion_days=exclusion_days,
            )
            sens_filas.append(
                {
                    "z_threshold": float(z),
                    "persistencia": int(p),
                    **{k: res[k] for k in ("eventos_evaluables", "eventos_alertados", "recall")},
                    "n_sitio_semana_fuera_eventos": load["n_sitio_semana_evaluables"],
                    "n_alertas_fuera_eventos": load["n_sitio_semana_alerta"],
                    "tasa_alerta_fuera_eventos": load["tasa_alerta"],
                }
            )
    pd.DataFrame(sens_filas).to_csv(Path(args.out_dir) / "sensibilidad.csv", index=False)

    site_events.to_csv(Path(args.out_dir) / "sitios_evento.csv", index=False)

    manifiesto = {
        "fecha_ejecucion_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "protocolo": cfg["protocol"],
        "protocolo_sha256": _sha256(ROOT / cfg["protocol"]),
        "config_sha256": _sha256(Path(args.config)),
        "features": str(Path(args.features).relative_to(ROOT))
        if Path(args.features).is_relative_to(ROOT)
        else str(args.features),
        "features_sha256": _sha256(Path(args.features)),
        "features_filas": int(len(features)),
        "sitios": int(features["site_key"].nunique()),
        "semanas": int(features["week_start"].nunique()),
        "regla_primaria": "alert_flags(z_threshold=2, persistence_weeks=2, coverage_min=0.15); solo CHL 4 km MY, latencia 8 d, ventana 7–14 d",
        "cohorte_primaria": primaria,
        "cohorte_secundaria": secundaria,
        "descriptiva": list(cfg["descriptivo"]),
    }
    (Path(args.out_dir) / "manifiesto.json").write_text(
        json.dumps(manifiesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(reglas.to_string(index=False))
    print("\neventos primaria:")
    print(
        ev10.loc[
            ev10.cohorte.eq("primaria"),
            [
                "evento",
                "evaluable",
                "alerta_en_ventana",
                "lead_time_dias",
                "n_casos_evaluables",
                "n_casos_alertados",
            ],
        ].to_string(index=False)
    )
    print("\ncarga:")
    print(carga.to_string(index=False))
    print("\ncarga ACS:")
    print(pd.DataFrame([acs_load]).to_string(index=False))
    print("\nsensibilidad (primaria):")
    print(pd.DataFrame(sens_filas).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
