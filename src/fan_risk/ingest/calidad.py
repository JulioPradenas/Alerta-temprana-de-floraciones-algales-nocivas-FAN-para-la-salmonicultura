"""Chequeos de calidad de las tablas CHL ingestadas (S2, E2.5).

La regla de oro del PLAN: nada entra sin ``dataset_id``, versión, fecha de
descarga, ``flags`` y cobertura; nunca se imputa un píxel de fiordo sin
marcarlo. Este módulo verifica esas condiciones sobre una tabla larga
(partición Parquet) y devuelve el resumen que se reporta.

No imputa nada: si un píxel de tierra viene con ``chl`` finito, falla.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = ["COLUMNAS_REQUERIDAS", "resumen_calidad", "validar_tabla_chl"]

COLUMNAS_REQUERIDAS = [
    "time",
    "latitude",
    "longitude",
    "chl",
    "chl_uncertainty",
    "flags",
    "dataset_id",
    "version",
    "downloaded_at",
]
_COLUMNAS_META = ["dataset_id", "version", "downloaded_at"]


def _bit(flags: pd.Series, bit: int) -> pd.Series:
    return (flags.astype("int64") & bit) == bit


def validar_tabla_chl(df: pd.DataFrame, *, tiene_centro: bool = False) -> dict:
    """Valida una partición y devuelve métricas de calidad.

    Raises
    ------
    ValueError
        Si falta una columna, hay nulos donde no debe haberlos, coordenadas
        fuera de rango, ``chl`` infinito o fuera de [0, 1000], o hay ``chl``
        finito en píxeles marcados como tierra (``flags & 1``).
    """
    requeridas = COLUMNAS_REQUERIDAS + (["centro"] if tiene_centro else [])
    faltan = [c for c in requeridas if c not in df.columns]
    if faltan:
        raise ValueError(f"faltan columnas: {faltan}")
    if df.empty:
        raise ValueError("partición vacía")

    for col in ["time", "latitude", "longitude", "flags", *_COLUMNAS_META]:
        if df[col].isna().any():
            raise ValueError(f"{col} tiene nulos")
    if tiene_centro and (df["centro"].isna().any() or df["centro"].nunique() != 1):
        raise ValueError("centro nulo o con más de un valor en la partición")

    lat = df["latitude"].astype(float)
    lon = df["longitude"].astype(float)
    if not lat.between(-90, 90).all():
        raise ValueError("latitude fuera de [-90, 90]")
    if not lon.between(-180, 180).all():
        raise ValueError("longitude fuera de [-180, 180]")

    flags = df["flags"].astype("int64")
    if not flags.between(0, 3).all():
        raise ValueError("flags fuera del rango esperado 0..3")

    chl = df["chl"].astype("float64")
    if np.isinf(chl.to_numpy()).any():
        raise ValueError("chl tiene infinitos")
    finitos = chl.dropna()
    if ((finitos < 0) | (finitos > 1000)).any():
        raise ValueError("chl finito fuera de [0, 1000] mg/m³")

    tierra = _bit(flags, 1)
    if df.loc[tierra, "chl"].notna().any():
        raise ValueError("hay chl finito en píxeles marcados como tierra (flags & 1)")

    n_total = len(df)
    n_valid = int(chl.notna().sum())
    n_tierra = int(tierra.sum())
    n_agua = n_total - n_tierra
    return {
        "n_total": n_total,
        "n_valid": n_valid,
        "coverage_frac": n_valid / n_total if n_total else float("nan"),
        "land_frac": n_tierra / n_total if n_total else float("nan"),
        "coverage_water_frac": n_valid / n_agua if n_agua else float("nan"),
        "n_land": n_tierra,
        "n_interpolated": int(_bit(flags, 2).sum()),
        "flags_counts": {int(k): int(v) for k, v in flags.value_counts().sort_index().items()},
        "chl_max": float(finitos.max()) if len(finitos) else float("nan"),
        "n_times": int(pd.to_datetime(df["time"]).nunique()),
    }


def resumen_calidad(df: pd.DataFrame, *, tiene_centro: bool = False) -> dict:
    """Alias explícito de :func:`validar_tabla_chl` para scripts/reportes."""
    return validar_tabla_chl(df, tiene_centro=tiene_centro)
