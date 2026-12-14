"""Crosswalk de centros de cultivo ↔ Área de Concentración de Siembra (ACS).

La planilla de seguimiento de contingencia FAN de SERNAPESCA **no trae una
lista de centros: trae tres**, y las tres discrepan entre sí en decenas de
filas. Este módulo las carga por separado, las cruza y deja una única
columna ``acs_final`` con la procedencia de cada etiqueta registrada.

Las tres fuentes
----------------
``Centros de cultivo`` (hoja oculta)
    Columnas ``Centro``, ``ACS``, ``MZ``. 1.354 filas, 1.354 códigos únicos.
    Es la única que trae la macrozona. No distingue ``43A`` de ``43B``: usa
    ``43`` para ambas y ``SIN ACS`` cuando no hay asignación.

``Hoja3`` bloque 1 (columnas J:M)
    ``Región``, ``Codigo Centro``, ``Nombre Area``, ``Propietario``.
    1.359 filas. Es el listado más fino: desdobla ``43A``/``43B``, trae
    ``58`` y ``53``, y es el que alimenta los desplegables por región
    (nombres definidos ``x``, ``xi``, ``xii``, ``ix``, ``xiv``).

``Hoja3`` bloque 2 (columnas O:R)
    Mismo esquema, 1.410 filas con 1.405 códigos únicos (5 filas duplicadas
    en 4 códigos). **Es el bloque que el formulario consulta**: las celdas
    ``I3`` y ``C4`` de ``1. Información general`` son
    ``VLOOKUP($F$3, Hoja3!$P$2:$R$1411, 2|3, FALSE)``, es decir ACS y
    empresa salen de aquí.

Por qué la etiqueta final no es "la de la hoja que parece oficial"
-------------------------------------------------------------------
Ninguna fuente gana en las 1.354 filas, así que no se elige una por
decreto: se vota. Para cada centro se juntan las ACS no nulas de las tres
fuentes y se toma la que sostienen más fuentes. El único empate posible
—tres valores distintos, sin mayoría— se rompe a favor del bloque 2,
porque es el valor que el propio SERNAPESCA ve en pantalla al llenar la
planilla; ante un desacuerdo operativo conviene que la etiqueta del
proyecto coincida con la del formulario.

En los datos de la planilla 2026-12-14 el voto resuelve el 100 %: solo
``100068`` queda 2 a 1 (``Centros de cultivo`` y bloque 2 dicen ``10A``;
el bloque 1 dice ``10B``). ``120123`` figura como ``SIN ACS`` en
``Centros de cultivo`` y como ``58`` en ambos bloques de ``Hoja3``; la
mayoría gana y el centro queda marcado con ``acs_declarada=False``.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

__all__ = [
    "ACS_DISCREPANCIAS_ESPERADAS",
    "ACS_SIN_ASIGNAR",
    "COLUMNAS_BLOQUE",
    "PLANILLA_POR_DEFECTO",
    "SHEET_CENTROS",
    "SHEET_HOJA3",
    "Crosswalk",
    "Hoja3",
    "build_crosswalk",
    "crosswalk",
    "load_centros",
    "load_hoja3",
]

#: Ruta de la planilla descargada (``data/`` no se versiona).
PLANILLA_POR_DEFECTO = Path("data/raw/sernapesca/planilla_FAN_20261214.xlsx")

SHEET_CENTROS = "Centros de cultivo"
SHEET_HOJA3 = "Hoja3"

#: Valor que ``Centros de cultivo`` usa cuando no hay ACS asignada.
ACS_SIN_ASIGNAR = "SIN ACS"

#: Columnas de los dos bloques de ``Hoja3``, tras normalizar el encabezado.
COLUMNAS_BLOQUE = ["region", "centro", "acs", "propietario"]

#: Desacuerdos de ACS entre ``Centros de cultivo`` y el bloque 1 de ``Hoja3``
#: medidos el 2026-12-14. Se declaran aquí para que un test los vigile: si
#: SERNAPESCA publica una planilla nueva y la lista cambia, queremos enterarnos
#: por el test y no por un informe silencioso.
ACS_DISCREPANCIAS_ESPERADAS = {
    "100068": ("10A", "10B"),
    "120123": ("SIN ACS", "58"),
    "120151": ("43", "43B"),
    "120153": ("43", "43A"),
    "120155": ("43", "43B"),
    "120171": ("43", "43B"),
    "120172": ("43", "43B"),
    "120173": ("43", "43A"),
    "120181": ("43", "43A"),
}

#: Rango de columnas de cada bloque de ``Hoja3`` (0-based, semiabierto).
_BLOQUES = {"b1": (9, 13), "b2": (14, 18)}

#: Orden de desempate cuando las tres fuentes dicen cosas distintas.
_DESEMPATE = ("b2", "cc", "b1")


def _normalizar_codigo(serie: pd.Series) -> pd.Series:
    """Deja el código de centro como texto sin espacios ni sufijo ``.0``."""
    limpio = serie.astype("string").str.strip()
    limpio = limpio.str.replace(r"\.0+$", "", regex=True)
    return limpio.replace({"": pd.NA, "nan": pd.NA})


def _normalizar_texto(serie: pd.Series) -> pd.Series:
    """Recorta espacios y pasa a mayúsculas, preservando los nulos."""
    limpio = serie.astype("string").str.strip().str.upper()
    return limpio.replace({"": pd.NA, "nan": pd.NA})


def _o_none(valor: object) -> str | None:
    """Convierte cualquier marca de nulo de pandas en ``None``.

    ``pd.NA`` no es ``None``: al compararlo con ``==`` devuelve ``pd.NA`` y
    cualquier ``if`` revienta. Se normaliza en la frontera para que el resto
    del módulo pueda razonar con ``is None``.
    """
    if valor is None or pd.isna(valor):
        return None
    return str(valor)


def load_centros(path: str | Path) -> pd.DataFrame:
    """Carga la hoja ``Centros de cultivo``: universo y macrozona.

    Returns
    -------
    pandas.DataFrame
        Columnas ``centro``, ``acs_cc``, ``macrozona`` y ``acs_declarada``.
        ``acs_cc`` queda en ``None`` cuando la hoja dice ``SIN ACS``, y
        ``acs_declarada`` distingue ese caso de una celda vacía.
    """
    crudo = pd.read_excel(path, sheet_name=SHEET_CENTROS, usecols="A:C", dtype=str)
    crudo.columns = ["centro", "acs_cc", "macrozona"]

    acs = _normalizar_texto(crudo["acs_cc"])
    salida = pd.DataFrame(
        {
            "centro": _normalizar_codigo(crudo["centro"]),
            "acs_declarada": acs.notna() & (acs != ACS_SIN_ASIGNAR),
            "acs_cc": acs.where(acs != ACS_SIN_ASIGNAR),
            "macrozona": _normalizar_texto(crudo["macrozona"]),
        }
    )
    return salida.dropna(subset=["centro"]).reset_index(drop=True)


@dataclass(frozen=True)
class Hoja3:
    """Los dos bloques de ``Hoja3``, ya normalizados y deduplicados."""

    b1: pd.DataFrame
    b2: pd.DataFrame
    duplicados_b2: pd.DataFrame
    """Filas del bloque 2 cuyo código aparece más de una vez (todas las copias)."""


def load_hoja3(path: str | Path) -> Hoja3:
    """Carga ``Hoja3`` una sola vez y separa sus dos bloques.

    El bloque 2 repite 5 filas idénticas en 4 códigos (``100099`` ×2,
    ``100117`` ×3, ``100367`` ×2, ``110005`` ×2). Como las filas son
    idénticas carácter a carácter, deduplicar no descarta información: se
    conserva la primera aparición de cada código y se guarda una copia de las
    filas repetidas en ``duplicados_b2`` para poder auditarlas.

    Returns
    -------
    Hoja3
        ``b1`` y ``b2`` con columnas ``region``, ``centro``, ``acs``,
        ``propietario`` (véase :data:`COLUMNAS_BLOQUE`), sin filas vacías y
        con el código normalizado. ``b2`` ya viene deduplicado.
    """
    crudo = pd.read_excel(path, sheet_name=SHEET_HOJA3, header=None, dtype=str)
    bloques = {}
    for nombre, (desde, hasta) in _BLOQUES.items():
        bloque = crudo.iloc[1:, desde:hasta].copy()
        bloque.columns = COLUMNAS_BLOQUE
        bloque["region"] = _normalizar_texto(bloque["region"])
        bloque["centro"] = _normalizar_codigo(bloque["centro"])
        bloque["acs"] = _normalizar_texto(bloque["acs"])
        bloque["propietario"] = _normalizar_texto(bloque["propietario"])
        bloques[nombre] = bloque.dropna(subset=["centro"]).reset_index(drop=True)

    b2 = bloques["b2"]
    duplicados = (
        b2.loc[b2.duplicated(subset=["centro"], keep=False)]
        .sort_values("centro")
        .reset_index(drop=True)
    )
    return Hoja3(
        b1=bloques["b1"],
        b2=b2.drop_duplicates(subset=["centro"], keep="first").reset_index(drop=True),
        duplicados_b2=duplicados,
    )


@dataclass(frozen=True)
class Crosswalk:
    """Resultado del cruce: la tabla final y las filas que no cuadraron."""

    centros: pd.DataFrame
    duplicados_b2: pd.DataFrame
    conflictos: pd.DataFrame
    solo_cc: pd.DataFrame
    solo_hoja3: pd.DataFrame

    @property
    def n_acs(self) -> int:
        """Cantidad de ACS distintas con al menos un centro asignado."""
        return int(self.centros["acs_final"].nunique())

    @property
    def cobertura(self) -> float:
        """Fracción de centros con ACS asignada (0 a 1)."""
        return 1.0 - self.centros["acs_final"].isna().mean()


def _votar(valores: dict[str, str | None]) -> tuple[str | None, str]:
    """Elige la ACS que sostienen más fuentes y dice cuáles la sostienen."""
    limpios = {fuente: _o_none(acs) for fuente, acs in valores.items()}
    presentes = {fuente: acs for fuente, acs in limpios.items() if acs is not None}
    if not presentes:
        return None, "sin_acs"

    votos = Counter(presentes.values())
    maximo = max(votos.values())
    ganadores = [acs for acs, n in votos.items() if n == maximo]
    if len(ganadores) > 1:
        # Sin mayoría: se respeta el orden de _DESEMPATE.
        for fuente in _DESEMPATE:
            if presentes.get(fuente) in ganadores:
                ganador = presentes[fuente]
                break
        else:  # pragma: no cover - _DESEMPATE cubre las tres fuentes
            ganador = ganadores[0]
    else:
        ganador = ganadores[0]

    fuentes = [fuente for fuente, acs in presentes.items() if acs == ganador]
    # Etiqueta estable y legible: cc, b1, b2 en ese orden.
    orden = {"cc": 0, "b1": 1, "b2": 2}
    etiqueta = "+".join(sorted(fuentes, key=orden.__getitem__))
    return ganador, etiqueta


def crosswalk(centros: pd.DataFrame, hoja3: Hoja3) -> Crosswalk:
    """Cruza el universo de ``Centros de cultivo`` con los dos bloques de ``Hoja3``.

    El universo son los 1.354 centros de ``Centros de cultivo``. Los códigos
    que solo aparecen en ``Hoja3`` no entran a la tabla, pero se devuelven en
    ``solo_hoja3`` porque su ausencia es un hallazgo, no un detalle.
    """
    b1, b2 = hoja3.b1, hoja3.b2
    tabla = centros.copy()
    tabla = tabla.merge(
        b1[["centro", "acs", "region"]].rename(columns={"acs": "acs_b1", "region": "region_b1"}),
        on="centro",
        how="left",
    )
    tabla = tabla.merge(
        b2[["centro", "acs", "region"]].rename(columns={"acs": "acs_b2", "region": "region_b2"}),
        on="centro",
        how="left",
    )

    fuentes_por_fila = [
        {"cc": _o_none(f.acs_cc), "b1": _o_none(f.acs_b1), "b2": _o_none(f.acs_b2)}
        for f in tabla.itertuples(index=False)
    ]
    votos = [_votar(fuentes) for fuentes in fuentes_por_fila]
    tabla["acs_final"] = [v[0] for v in votos]
    tabla["origen_acs"] = [v[1] for v in votos]
    tabla["n_acs_distintas"] = [
        len({a for a in fuentes.values() if a is not None}) for fuentes in fuentes_por_fila
    ]
    tabla["conflicto"] = tabla["n_acs_distintas"] > 1
    # La región del bloque 2 manda; b1 cubre los 5 centros que b2 no trae.
    tabla["region"] = tabla["region_b2"].where(tabla["region_b2"].notna(), tabla["region_b1"])
    tabla = tabla.drop(columns=["region_b1", "region_b2"])

    universo = set(centros["centro"])
    conflictos = tabla.loc[
        tabla["conflicto"],
        ["centro", "region", "macrozona", "acs_cc", "acs_b1", "acs_b2", "acs_final"],
    ]
    solo_cc = tabla.loc[
        ~tabla["centro"].isin(set(b1["centro"]) | set(b2["centro"])),
        ["centro", "region", "macrozona", "acs_cc", "acs_final"],
    ]
    solo_hoja3 = (
        pd.concat(
            [
                b1.loc[~b1["centro"].isin(universo), COLUMNAS_BLOQUE].assign(bloque="b1"),
                b2.loc[~b2["centro"].isin(universo), COLUMNAS_BLOQUE].assign(bloque="b2"),
            ]
        )
        .drop_duplicates(subset=["centro"])
        .reset_index(drop=True)
    )
    return Crosswalk(
        centros=tabla,
        duplicados_b2=hoja3.duplicados_b2,
        conflictos=conflictos.reset_index(drop=True),
        solo_cc=solo_cc.reset_index(drop=True),
        solo_hoja3=solo_hoja3,
    )


def build_crosswalk(path: str | Path) -> Crosswalk:
    """Carga la planilla completa y devuelve el cruce listo para publicar."""
    return crosswalk(load_centros(path), load_hoja3(path))
