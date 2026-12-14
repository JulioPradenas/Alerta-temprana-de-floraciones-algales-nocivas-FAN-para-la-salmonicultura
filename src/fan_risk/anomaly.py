"""Anomalías robustas de clorofila (PLAN.md §7.1).

Se trabaja sobre ``log10(CHL + eps)`` en lugar de la concentración cruda,
porque la variable es log-normal: sin la transformación, la media y la
desviación estándar quedan dominadas por los blooms y el umbral deja de
distinguir un evento de un día normal.

La desviación se estima con MAD (median absolute deviation) y no con la
desviación estándar, por la misma razón: con tres eventos en diez años,
unos pocos píxeles extremos inflan sigma y silencian la señal.

Nota de nomenclatura: estas funciones usan numpy. Si el array es un
``xarray.DataArray``, se conservan coordenadas y atributos.
"""

from __future__ import annotations

import numpy as np

__all__ = [
    "MAD_TO_SIGMA",
    "anomaly_z",
    "log_chlorophyll",
    "robust_center_scale",
]

#: Factor para que el MAD sea comparable con una desviación estándar bajo
#: normalidad (1 / Phi^-1(3/4)).
MAD_TO_SIGMA = 1.4826

#: Suelo de la clorofila antes del logaritmo, en mg/m³. Evita ``log10(0)``
#: sin alterar el orden de magnitud de los valores válidos.
CHL_EPS = 0.1


def log_chlorophyll(chl: np.ndarray, eps: float = CHL_EPS) -> np.ndarray:
    """Transforma clorofila a ``log10(CHL + eps)``.

    Parameters
    ----------
    chl:
        Concentración de clorofila en mg/m³. Los valores no finitos
        (típicamente píxeles en tierra o bajo nubosidad) se conservan como
        ``NaN`` en la salida en lugar de convertirse en un número.
    eps:
        Suelo sumado antes del logaritmo.

    Returns
    -------
    numpy.ndarray
        Array de la misma forma, en unidades log10.
    """
    arr = np.asarray(chl, dtype="float64")
    with np.errstate(invalid="ignore"):
        out = np.log10(arr + eps)
    # Un valor negativo de clorofila es físicamente imposible: es un artefacto
    # de recuperación. Se marca como no válido en vez de forzarlo.
    out = np.where(arr < 0, np.nan, out)
    return out


def robust_center_scale(values: np.ndarray) -> tuple[float, float]:
    """Mediana y sigma robusta (MAD escalado) ignorando ``NaN``.

    Returns
    -------
    (center, scale)
        ``center`` es la mediana. ``scale`` es ``1.4826 * MAD``. Si no hay
        valores finitos, devuelve ``(nan, nan)``. Si el MAD es cero (serie
        constante), ``scale`` se devuelve como ``0.0`` y quien consuma debe
        tratarlo como "sin dispersión" en lugar de dividir por cero.
    """
    arr = np.asarray(values, dtype="float64")
    finite = arr[np.isfinite(arr)]
    if finite.size == 0:
        return (np.nan, np.nan)

    center = float(np.median(finite))
    mad = float(np.median(np.abs(finite - center)))
    return (center, MAD_TO_SIGMA * mad)


def anomaly_z(
    chl: np.ndarray,
    *,
    baseline: np.ndarray | None = None,
    center: float | None = None,
    scale: float | None = None,
    eps: float = CHL_EPS,
) -> np.ndarray:
    """Anomalía estandarizada de clorofila respecto a una línea base.

    La línea base se puede entregar de dos formas, en este orden de prioridad:

    1. ``center`` y ``scale`` explícitos (ya calculados por quien llama).
    2. ``baseline``: la serie o ventana de referencia de la cual se derivan
       mediana y MAD.

    Si no se entrega ninguno, la anomalía se calcula contra la propia serie
    de entrada. **Esto último es solo válido para exploración**, porque usa
    datos del futuro y produce leakage; el backtest ``as-of`` (PLAN.md §7.4)
    debe pasar siempre una línea base construida solo con datos disponibles
    en la fecha simulada.

    Parameters
    ----------
    chl:
        Clorofila observada, en mg/m³.
    baseline:
        Valores de referencia. Se aplanan antes de estimar mediana y MAD.
    center, scale:
        Estadísticos de la línea base, si ya se conocen.
    eps:
        Suelo del logaritmo.

    Returns
    -------
    numpy.ndarray
        z-score con la forma de ``chl``. ``NaN`` donde la entrada no es
        válida o donde la línea base no tiene dispersión.
    """
    z_log = log_chlorophyll(chl, eps=eps)

    if center is None or scale is None:
        ref = z_log if baseline is None else log_chlorophyll(baseline, eps=eps)
        center, scale = robust_center_scale(np.ravel(ref))

    if not np.isfinite(scale) or scale == 0.0:
        return np.full_like(z_log, np.nan)

    return (z_log - center) / scale
