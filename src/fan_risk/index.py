"""Índice de riesgo explicable v0 (S3, E3.3).

El índice no es un clasificador entrenado: aplica reglas transparentes y pesos
versionados en YAML sobre anomalías por sitio y semana (PLAN.md §7.3). Cada
fila devuelve el nivel, el puntaje de precursores y la contribución de cada
variable, de modo que una alerta se pueda auditar sin abrir el código.

Niveles:

- ``alerta``: anomalía de CHL fuerte y persistente (por defecto ``z ≥ 2``
  durante dos semanas consecutivas).
- ``vigilancia``: anomalía de CHL moderada o al menos dos precursores fuertes.
- ``normal``: sin señal ni precursores.
- ``sin_dato``: cobertura insuficiente, CHL ausente o línea base incompleta.
  No se convierte en ``normal`` por defecto.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

__all__ = [
    "DEFAULT_CONFIG_PATH",
    "add_risk_index",
    "cargar_config",
    "explicar",
]

#: Configuración por defecto dentro del repo.
DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "index_v0.yaml"


def cargar_config(path: str | Path = DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    """Carga y valida el YAML de reglas. No acepta umbrales implícitos."""
    ruta = Path(path)
    with ruta.open(encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    if not isinstance(cfg, dict):
        raise ValueError("la configuración del índice debe ser un mapeo YAML")
    for clave in ("version", "coverage_min", "chl", "precursores"):
        if clave not in cfg:
            raise ValueError(f"configuración sin clave requerida: {clave}")
    if not 0 <= float(cfg["coverage_min"]) <= 1:
        raise ValueError("coverage_min debe estar en [0, 1]")
    chl = cfg["chl"]
    for clave in ("variable", "vigilancia_threshold", "alerta_threshold"):
        if clave not in chl:
            raise ValueError(f"configuración chl sin clave: {clave}")
    if float(chl["alerta_threshold"]) < float(chl["vigilancia_threshold"]):
        raise ValueError("alerta_threshold no puede ser menor que vigilancia_threshold")
    indices = cfg["precursores"].get("indicators", {})
    if not isinstance(indices, dict) or not indices:
        raise ValueError("precursores.indicators debe ser un mapeo no vacío")
    for nombre, ind in indices.items():
        for clave in ("variable", "direction", "threshold", "weight"):
            if clave not in ind:
                raise ValueError(f"indicador {nombre} sin clave: {clave}")
        if ind["direction"] not in ("high", "low"):
            raise ValueError(f"dirección inválida en {nombre}: {ind['direction']}")
        if float(ind["weight"]) < 0:
            raise ValueError(f"peso negativo en {nombre}")
    return cfg


def _indicator(valor: float, *, direction: str, threshold: float) -> bool:
    if not np.isfinite(valor):
        return False
    return bool(valor >= threshold if direction == "high" else valor <= threshold)


def _persistence(
    frame: pd.DataFrame,
    *,
    site_col: str,
    date_col: str,
    variable: str,
    threshold: float,
) -> pd.Series:
    """Semanas consecutivas (exactamente 7 días) con ``variable >= threshold``."""
    ordered = frame.sort_values([site_col, date_col]).copy()
    result = pd.Series(0, index=ordered.index, dtype="int64")
    for _, group in ordered.groupby(site_col, sort=False):
        anterior = None
        racha = 0
        for idx, row in group.iterrows():
            fecha = pd.Timestamp(row[date_col])
            valor = row[variable]
            if pd.notna(valor) and float(valor) >= threshold:
                if anterior is not None and (fecha - anterior).days == 7:
                    racha += 1
                else:
                    racha = 1
            else:
                racha = 0
            result.loc[idx] = racha
            anterior = fecha
    return result.loc[frame.index]


def explicar(
    row: pd.Series,
    cfg: dict[str, Any],
    *,
    persistence: int,
    precursores: int,
    score: float,
) -> str:
    """Construye la explicación JSON de una fila (variables + contribuciones)."""
    chl_cfg = cfg["chl"]
    items: list[dict[str, Any]] = [
        {
            "variable": "chl",
            "valor": None
            if pd.isna(row.get(chl_cfg["variable"]))
            else float(row[chl_cfg["variable"]]),
            "umbral": float(chl_cfg["vigilancia_threshold"]),
            "peso": 1.0,
            "indicador": bool(
                pd.notna(row.get(chl_cfg["variable"]))
                and float(row[chl_cfg["variable"]]) >= float(chl_cfg["vigilancia_threshold"])
            ),
            "contribucion": 0.0,
            "nota": f"persistencia z≥{chl_cfg['alerta_threshold']}: {persistence} semana(s)",
        }
    ]
    for nombre, ind in cfg["precursores"]["indicators"].items():
        variable = ind["variable"]
        valor = row.get(variable)
        disponible = variable in row and pd.notna(valor)
        indicador = bool(
            disponible
            and _indicator(
                float(valor), direction=ind["direction"], threshold=float(ind["threshold"])
            )
        )
        items.append(
            {
                "variable": variable,
                "indicador": indicador,
                "valor": float(valor) if disponible else None,
                "umbral": float(ind["threshold"]),
                "direccion": ind["direction"],
                "peso": float(ind["weight"]),
                "contribucion": float(ind["weight"]) if indicador else 0.0,
                "disponible": bool(disponible),
                "label": ind.get("label", nombre),
            }
        )
    return json.dumps(
        {
            "version": cfg["version"],
            "nivel": row.get("risk_level"),
            "score": round(float(score), 4),
            "precursores_fuertes": int(precursores),
            "persistencia_chl": int(persistence),
            "variables": items,
        },
        ensure_ascii=False,
    )


def add_risk_index(
    features: pd.DataFrame,
    cfg: dict[str, Any] | None = None,
    *,
    site_col: str = "site_key",
    date_col: str = "week_start",
) -> pd.DataFrame:
    """Agrega ``risk_level``, ``score``, persistencia y explicación por fila.

    Requiere ``z_chl`` (por defecto ``chl.variable``) y ``coverage_frac``.
    Las columnas de precursores son opcionales: si faltan, el indicador queda
    en ``False`` y se registra ``disponible=False`` en la explicación. Esto
    permite probar el índice antes de completar física/ERA5, pero no convierte
    la ausencia de dato en evidencia de riesgo bajo.
    """
    cfg = cargar_config() if cfg is None else cfg
    data = features.copy()
    if site_col not in data or date_col not in data:
        raise ValueError("faltan site_key o week_start en las features")
    if "coverage_frac" not in data:
        raise ValueError("faltan coverage_frac en las features")
    variable = cfg["chl"]["variable"]
    if variable not in data:
        raise ValueError(f"falta la variable de CHL: {variable}")
    data[date_col] = pd.to_datetime(data[date_col])
    data = data.sort_values([site_col, date_col], kind="stable").reset_index(drop=True)

    umbral_vig = float(cfg["chl"]["vigilancia_threshold"])
    umbral_alerta = float(cfg["chl"]["alerta_threshold"])
    racha_alerta = int(cfg["chl"].get("alerta_persistence_weeks", 2))
    coverage_min = float(cfg["coverage_min"])

    data["persistencia_chl"] = _persistence(
        data, site_col=site_col, date_col=date_col, variable=variable, threshold=umbral_alerta
    )
    contributions: list[dict[str, bool]] = []
    for _, row in data.iterrows():
        contributions.append(
            {
                ind["variable"]: bool(
                    ind["variable"] in row
                    and pd.notna(row[ind["variable"]])
                    and _indicator(
                        float(row[ind["variable"]]),
                        direction=ind["direction"],
                        threshold=float(ind["threshold"]),
                    )
                )
                for ind in cfg["precursores"]["indicators"].values()
            }
        )
    data["precursores_fuertes"] = [sum(x.values()) for x in contributions]
    data["score"] = [
        round(
            sum(
                float(ind["weight"])
                for ind in cfg["precursores"]["indicators"].values()
                if flags[ind["variable"]]
            ),
            4,
        )
        for flags in contributions
    ]

    def nivel(row: pd.Series) -> str:
        chl = row[variable]
        cover = row["coverage_frac"]
        if pd.isna(chl) or pd.isna(cover) or float(cover) < coverage_min:
            return "sin_dato"
        if float(chl) >= umbral_alerta and int(row["persistencia_chl"]) >= racha_alerta:
            return "alerta"
        if float(chl) >= umbral_vig or int(row["precursores_fuertes"]) >= int(
            cfg["precursores"]["count_min"]
        ):
            return "vigilancia"
        return "normal"

    data["risk_level"] = data.apply(nivel, axis=1)
    data["explicacion"] = [
        explicar(
            row,
            cfg,
            persistence=int(row["persistencia_chl"]),
            precursores=int(row["precursores_fuertes"]),
            score=float(row["score"]),
        )
        for _, row in data.iterrows()
    ]
    return data
