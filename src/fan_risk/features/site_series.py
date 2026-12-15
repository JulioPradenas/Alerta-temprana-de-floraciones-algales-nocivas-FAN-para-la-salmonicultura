"""Agregación de CHL desde píxeles a series por sitio (S3, E3.1).

El pipeline no imputa: si un buffer no tiene píxeles válidos, los estadísticos
quedan en ``NaN`` y ``coverage_frac`` en 0. La tierra se reporta con
``land_frac`` y se excluye de los valores de CHL (el producto ya la trae como
``NaN``; el validador de S2 lo verifica).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = ["site_buffer_mask", "summarize_site_pixels"]


def site_buffer_mask(
    latitude: np.ndarray,
    longitude: np.ndarray,
    *,
    lat: float,
    lon: float,
    buffer_deg: float,
) -> np.ndarray:
    """Máscara booleana de píxeles dentro de un buffer cuadrado alrededor del sitio."""
    lat_arr = np.asarray(latitude, dtype="float64")
    lon_arr = np.asarray(longitude, dtype="float64")
    return (
        (lat_arr >= lat - buffer_deg)
        & (lat_arr <= lat + buffer_deg)
        & (lon_arr >= lon - buffer_deg)
        & (lon_arr <= lon + buffer_deg)
    )


def summarize_site_pixels(
    chl: np.ndarray,
    flags: np.ndarray,
    *,
    land_bit: int = 1,
) -> dict[str, float | int]:
    """Resumen de un buffer de sitio para un día o mes.

    ``coverage_frac`` usa todos los píxeles del buffer (incluye tierra), igual
    que C2/E2.5. Los estadísticos de CHL se calculan solo sobre valores finitos.
    """
    arr = np.asarray(chl, dtype="float64")
    fl = np.asarray(flags, dtype="int64")
    if arr.shape != fl.shape:
        raise ValueError("chl y flags deben tener la misma forma")
    total = int(arr.size)
    valid_mask = np.isfinite(arr)
    n_valid = int(valid_mask.sum())
    land_mask = (fl & land_bit) == land_bit
    n_land = int(land_mask.sum())
    out: dict[str, float | int] = {
        "n_total_pixels": total,
        "n_valid_pixels": n_valid,
        "n_land_pixels": n_land,
        "coverage_frac": n_valid / total if total else float("nan"),
        "land_frac": n_land / total if total else float("nan"),
        "chl_median": float("nan"),
        "chl_p90": float("nan"),
        "chl_max": float("nan"),
        "frac_gt10": float("nan"),
        "frac_gt20": float("nan"),
    }
    if n_valid:
        vals = arr[valid_mask]
        out.update(
            {
                "chl_median": float(np.median(vals)),
                "chl_p90": float(np.percentile(vals, 90)),
                "chl_max": float(vals.max()),
                "frac_gt10": float((vals > 10.0).mean()),
                "frac_gt20": float((vals > 20.0).mean()),
            }
        )
    return out


def site_metadata(sites: pd.DataFrame) -> pd.DataFrame:
    """Normaliza el catálogo C4 a las columnas que usan los marts."""
    required = {"centro", "lat", "lon"}
    if missing := required - set(sites.columns):
        raise ValueError(f"faltan columnas en sitios: {sorted(missing)}")
    out = sites.copy()
    out["site_key"] = out["centro"].astype(str)
    out["lat"] = out["lat"].astype("float64")
    out["lon"] = out["lon"].astype("float64")
    for col in ("evento", "rol", "acs"):
        if col not in out.columns:
            out[col] = pd.NA
    return out[["site_key", "evento", "rol", "acs", "lat", "lon"]]
