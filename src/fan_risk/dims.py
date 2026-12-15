"""Dimensiones base del piloto: ``dim_centro`` y ``dim_acs`` (S1, E1.1).

``dim_centro`` tiene una fila por centro del universo de la planilla FAN
(1.354) con la ACS resuelta por el crosswalk C1, su procedencia, región,
macrozona y una marca ``sitio_ancla`` para los centros del catálogo C4.
``dim_acs`` agrega esos centros por ACS (84 áreas operativas) con su región
y el conteo de centros.

Las dimensiones se generan desde ``reports/spike/C1_crosswalk.parquet`` y
``reports/spike/C4_sites.csv``; no dependen de ``data/`` (que no se versiona).
Los Parquet de salida se escriben en ``data/processed/`` y se regeneran con
``scripts/build_dimensions.py``.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import pandas as pd

__all__ = [
    "N_ACS_ESPERADAS",
    "N_CENTROS_ESPERADOS",
    "build_dim_acs",
    "build_dim_centro",
    "validar_dims",
    "write_dims",
]

#: Conteos de la planilla FAN v20260312 (C1, 14-dic-2026).
N_CENTROS_ESPERADOS = 1354
N_ACS_ESPERADAS = 84

_COLUMNAS_CENTRO = [
    "codigo_centro",
    "acs",
    "origen_acs",
    "region",
    "macrozona",
    "sitio_ancla",
]
_COLUMNAS_ACS = ["acs", "region", "n_centros"]


def _texto(serie: pd.Series) -> pd.Series:
    return serie.astype("string")


def build_dim_centro(
    crosswalk: pd.DataFrame,
    sitios: Iterable[str] = (),
) -> pd.DataFrame:
    """Construye ``dim_centro`` desde el crosswalk C1.

    Parameters
    ----------
    crosswalk:
        Tabla de ``reports/spike/C1_crosswalk.parquet`` (o equivalente) con
        ``centro``, ``acs_final``, ``origen_acs``, ``region`` y ``macrozona``.
    sitios:
        Códigos de centro del catálogo C4 (casos y controles). Se marcan con
        ``sitio_ancla=True``.
    """
    requeridas = {"centro", "acs_final", "origen_acs", "region", "macrozona"}
    faltan = requeridas - set(crosswalk.columns)
    if faltan:
        raise ValueError(f"crosswalk sin columnas: {sorted(faltan)}")
    if crosswalk["centro"].isna().any():
        raise ValueError("crosswalk con centro nulo")
    if crosswalk["centro"].duplicated().any():
        raise ValueError("crosswalk con centro duplicado")

    out = pd.DataFrame(
        {
            "codigo_centro": _texto(crosswalk["centro"]),
            "acs": _texto(crosswalk["acs_final"]),
            "origen_acs": _texto(crosswalk["origen_acs"]),
            "region": _texto(crosswalk["region"]),
            "macrozona": _texto(crosswalk["macrozona"]),
        }
    )
    codigos_sitio = {str(s) for s in sitios}
    out["sitio_ancla"] = out["codigo_centro"].isin(codigos_sitio).astype("bool")
    return out.sort_values("codigo_centro", kind="stable").reset_index(drop=True)[_COLUMNAS_CENTRO]


def build_dim_acs(dim_centro: pd.DataFrame) -> pd.DataFrame:
    """Agrega ``dim_centro`` por ACS: 84 filas con región y número de centros.

    Raises
    ------
    ValueError
        Si una ACS aparece con más de una región (el supuesto del catálogo es
        que la ACS no cruza regiones) o si hay ACS nula.
    """
    requeridas = {"codigo_centro", "acs", "region"}
    faltan = requeridas - set(dim_centro.columns)
    if faltan:
        raise ValueError(f"dim_centro sin columnas: {sorted(faltan)}")
    if dim_centro["acs"].isna().any():
        raise ValueError("hay centros sin ACS")

    agrupado = dim_centro.groupby("acs", dropna=False)
    regiones = agrupado["region"].nunique(dropna=True)
    if (regiones > 1).any():
        malas = regiones[regiones > 1].index.astype(str).tolist()
        raise ValueError(f"ACS con más de una región: {malas}")

    out = agrupado.agg(
        region=("region", "first"),
        n_centros=("codigo_centro", "size"),
    ).reset_index()
    out["acs"] = _texto(out["acs"])
    out["region"] = _texto(out["region"])
    out["n_centros"] = out["n_centros"].astype("int64")
    return out.sort_values("acs", kind="stable").reset_index(drop=True)[_COLUMNAS_ACS]


def validar_dims(dim_centro: pd.DataFrame, dim_acs: pd.DataFrame) -> None:
    """Fija los invariantes de E1.1: 1.354 centros, 84 ACS, claves únicas."""
    if list(dim_centro.columns) != _COLUMNAS_CENTRO:
        raise ValueError(f"columnas de dim_centro inesperadas: {list(dim_centro.columns)}")
    if list(dim_acs.columns) != _COLUMNAS_ACS:
        raise ValueError(f"columnas de dim_acs inesperadas: {list(dim_acs.columns)}")
    if len(dim_centro) != N_CENTROS_ESPERADOS:
        raise ValueError(
            f"dim_centro tiene {len(dim_centro)} filas; se esperaban {N_CENTROS_ESPERADOS}"
        )
    if len(dim_acs) != N_ACS_ESPERADAS:
        raise ValueError(f"dim_acs tiene {len(dim_acs)} filas; se esperaban {N_ACS_ESPERADAS}")
    if dim_centro["codigo_centro"].duplicated().any():
        raise ValueError("dim_centro tiene códigos duplicados")
    if dim_acs["acs"].duplicated().any():
        raise ValueError("dim_acs tiene ACS duplicadas")
    if int(dim_acs["n_centros"].sum()) != len(dim_centro):
        raise ValueError("la suma de n_centros de dim_acs no coincide con dim_centro")
    if dim_centro["acs"].isna().any():
        raise ValueError("dim_centro tiene ACS nula")


def write_dims(
    dim_centro: pd.DataFrame, dim_acs: pd.DataFrame, out_dir: str | Path = "data/processed"
) -> tuple[Path, Path]:
    """Valida y escribe las dos dimensiones como Parquet."""
    validar_dims(dim_centro, dim_acs)
    destino = Path(out_dir)
    destino.mkdir(parents=True, exist_ok=True)
    p_centro = destino / "dim_centro.parquet"
    p_acs = destino / "dim_acs.parquet"
    dim_centro.to_parquet(p_centro, index=False)
    dim_acs.to_parquet(p_acs, index=False)
    return p_centro, p_acs
