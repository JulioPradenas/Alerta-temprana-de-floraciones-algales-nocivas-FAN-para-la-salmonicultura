"""Acceso al L4 MY 300 m mensual de Copernicus Marine y medición de cobertura.

El producto es ``OCEANCOLOUR_GLO_BGC_L4_MY_009_104``, dataset
``cmems_obs-oc_glo_bgc-plankton_my_l4-olci-300m_P1M`` (zarr anónimo en S3, sin
cuenta). Los buckets y el sufijo de versión **no son estables**: se resuelven
desde el ``dataset.stac.json`` de cada ítem STAC, nunca se hardcodean
(``docs/fuentes.md``).

Hallazgo que este módulo deja fijado (medido el 2026-12-14, criterio C2)
-----------------------------------------------------------------------
Hay dos versiones del dataset en el bucket MY: ``202211`` y ``202611``. La
reprocesión ``202611`` llega con **abril y julio de 2016 anulados a nivel
global** (0 % de píxeles válidos y ``flags & LAND`` = 1 en el 99,90 % del
planeta), justo el mes del evento de Reloncaví. La versión ``202211`` sí trae
esos meses (abril-2016 global ≈ 8,71 %). Para Comau abr-2021 y Magallanes
oct-2026 ambas versiones coinciden pixel a pixel. Conclusión operativa: la
versión se fija por ``dataset_id`` y se re-verifica la cobertura cada vez que
aparece una versión nueva; no se sigue "la última" a ciegas.

Definición de ``coverage_frac``
-------------------------------
``n_valid / n_total`` dentro del recuadro del sitio, donde válido = ``CHL``
finito. El denominador incluye píxeles de tierra, así que la cobertura de un
recuadro con mucha costa se deprime aunque el mar esté bien observado; por eso
se reporta también ``land_frac`` y ``coverage_water_frac``
(``n_valid / n_pixeles_no_tierra``). El umbral GO del protocolo (≥ 15 %) se
aplica sobre ``coverage_frac``.

Los imports de red (``xarray``, ``s3fs``, ``zarr``) son *lazy*: este módulo se
importa sin ellos (p. ej. en CI, que instala solo ``.[dev]``) y las funciones
de red fallan con un mensaje claro si faltan.
"""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass
from urllib.parse import urlparse

import numpy as np

__all__ = [
    "PRODUCT_ID",
    "DATASET_BASE",
    "STAC_BASE",
    "S3_ENDPOINT",
    "VERSIONES_CONOCIDAS",
    "UMBRAL_C2",
    "SiteBox",
    "CoverageStats",
    "SITIOS_ANCLA",
    "coverage_stats",
    "passes_c2",
    "stac_dataset_url",
    "resolve_asset",
    "open_asset",
    "measure_box",
]

#: Producto y dataset del L4 mensual de 300 m.
PRODUCT_ID = "OCEANCOLOUR_GLO_BGC_L4_MY_009_104"
DATASET_BASE = "cmems_obs-oc_glo_bgc-plankton_my_l4-olci-300m_P1M"

#: Catálogo STAC público (S3, sin autenticación).
STAC_BASE = "https://stac.marine.copernicus.eu"

#: Endpoint S3 donde viven los zarr arco. Se deriva del ``href`` del STAC.
S3_ENDPOINT = "https://s3.waw3-1.cloudferro.com"

#: Versiones del dataset vistas en el bucket MY. ``202611`` anula abr/jul-2016.
VERSIONES_CONOCIDAS = ("202211", "202611")

#: Umbral GO del criterio C2 (``docs/protocolo_spike.md``).
UMBRAL_C2 = 0.15

#: Umbrales de señal reportados junto a la cobertura (mg/m³). No son el
#: criterio C2: solo describen si el recuadro contiene señal en el mes del
#: evento. Las fracciones se calculan sobre los píxeles **válidos**.
UMBRALES_SENAL = (20.0, 50.0)


@dataclass(frozen=True)
class SiteBox:
    """Recuadro geográfico de un sitio ancla y su mes de evento."""

    nombre: str
    lat_min: float
    lat_max: float
    lon_min: float
    lon_max: float
    mes_evento: str
    """Mes del evento en formato ``YYYY-MM`` (primer día del mes en el zarr)."""
    fuente: str
    """De dónde sale el recuadro. La planilla FAN no trae coordenadas."""


@dataclass(frozen=True)
class CoverageStats:
    """Cobertura y señal de una ventana (sitio × mes × versión)."""

    n_total: int
    n_valid: int
    coverage_frac: float
    """``n_valid / n_total``. Es la cantidad que compara el criterio C2."""
    land_frac: float
    """Fracción de píxeles con ``flags & LAND``. ``nan`` si no hay flags."""
    coverage_water_frac: float
    """``n_valid / n_pixeles_no_tierra``. ``nan`` si todo es tierra o no hay flags."""
    chl_max: float
    chl_mean_valid: float
    frac_gt20_valid: float
    """Fracción de píxeles **válidos** con CHL > 20 mg/m³."""
    frac_gt50_valid: float
    """Fracción de píxeles **válidos** con CHL > 50 mg/m³."""

    @property
    def passes_c2(self) -> bool:
        return self.coverage_frac >= UMBRAL_C2


#: Recuadros de los tres eventos del criterio C2. Comau es el recuadro ya
#: publicado en ``PLAN.md`` §3.1; Reloncaví es el seno (el evento
#: *Pseudochattonella* fue ahí, no en Chiloé); Magallanes es un proxy de fiordo
#: para el área 43A/43B (Multiexport Patagonia, centros 120151–120181, región
#: XII): la planilla no trae coordenadas de centro, así que el recuadro se
#: declara explícitamente como proxy de cuerpo de agua, no como buffer de un
#: centro. C4 deberá fijar los sitios de caso con coordenadas reales.
SITIOS_ANCLA: dict[str, SiteBox] = {
    "comau": SiteBox(
        nombre="Canal Messier / Comau",
        lat_min=-42.75,
        lat_max=-42.30,
        lon_min=-72.85,
        lon_max=-72.40,
        mes_evento="2021-04",
        fuente="Recuadro publicado en PLAN.md §3.1 (validado: reproduce 1.258/6.561 y máx 69,84).",
    ),
    "reloncavi": SiteBox(
        nombre="Seno de Reloncaví",
        lat_min=-42.05,
        lat_max=-41.45,
        lon_min=-73.15,
        lon_max=-72.35,
        mes_evento="2016-04",
        fuente="Seno de Reloncaví (bloom Pseudochattonella, Mardones et al. 2021).",
    ),
    "magallanes": SiteBox(
        nombre="Magallanes 43A/43B (proxy Seno Skyring)",
        lat_min=-53.10,
        lat_max=-52.35,
        lon_min=-72.75,
        lon_max=-71.15,
        mes_evento="2026-10",
        fuente="Proxy de fiordo para ACS 43A/43B (Multiexport Patagonia, oct-2026).",
    ),
}


def coverage_stats(
    chl: np.ndarray,
    flags: np.ndarray | None = None,
    *,
    land_bit: int = 1,
) -> CoverageStats:
    """Calcula cobertura y señal de una ventana ya recortada.

    Parameters
    ----------
    chl:
        Concentración de clorofila (mg/m³). Inválido = no finito (``NaN``).
    flags:
        Banderas del producto en la misma forma. El bit ``1`` es ``LAND``
        (``flag_meanings`` del zarr). Opcional: sin flags, ``land_frac`` y
        ``coverage_water_frac`` quedan en ``nan``.
    land_bit:
        Máscara del bit de tierra.

    Returns
    -------
    CoverageStats
        Conteo exacto de píxeles y fracciones. Si no hay píxeles válidos, las
        estadísticas de señal quedan en ``nan`` (no en 0: un mes vacío no es
        un mes con señal cero).
    """
    arr = np.asarray(chl, dtype="float64")
    n_total = int(arr.size)
    if flags is not None and np.asarray(flags).shape != arr.shape:
        raise ValueError(
            f"flags shape {np.asarray(flags).shape} != chl shape {arr.shape}: "
            "sin la misma ventana, land_frac sería silenciosamente incorrecta"
        )
    valido = np.isfinite(arr)
    n_valid = int(valido.sum())
    coverage_frac = (n_valid / n_total) if n_total else float("nan")

    if flags is None:
        land_frac = float("nan")
        coverage_water_frac = float("nan")
    else:
        fl = np.asarray(flags)
        es_tierra = (fl.astype("int64") & land_bit) == land_bit
        land_frac = float(es_tierra.mean()) if n_total else float("nan")
        n_agua = int((~es_tierra).sum())
        coverage_water_frac = (n_valid / n_agua) if n_agua else float("nan")

    if n_valid == 0:
        return CoverageStats(
            n_total=n_total,
            n_valid=0,
            coverage_frac=coverage_frac,
            land_frac=land_frac,
            coverage_water_frac=coverage_water_frac,
            chl_max=float("nan"),
            chl_mean_valid=float("nan"),
            frac_gt20_valid=float("nan"),
            frac_gt50_valid=float("nan"),
        )

    v = arr[valido]
    return CoverageStats(
        n_total=n_total,
        n_valid=n_valid,
        coverage_frac=coverage_frac,
        land_frac=land_frac,
        coverage_water_frac=coverage_water_frac,
        chl_max=float(v.max()),
        chl_mean_valid=float(v.mean()),
        frac_gt20_valid=float((v > UMBRALES_SENAL[0]).mean()),
        frac_gt50_valid=float((v > UMBRALES_SENAL[1]).mean()),
    )


def passes_c2(stats: CoverageStats) -> bool:
    """``True`` si la ventana cumple el umbral GO de C2 (≥ 15 %)."""
    return stats.passes_c2


def stac_dataset_url(version: str) -> str:
    """URL del ``dataset.stac.json`` de una versión del producto 300 m."""
    return f"{STAC_BASE}/metadata/{PRODUCT_ID}/{DATASET_BASE}_{version}/dataset.stac.json"


def resolve_asset(version: str, asset: str = "timeChunked") -> tuple[str, str, str]:
    """Resuelve ``(endpoint, bucket, key)`` del asset en el bucket arco, vía STAC.

    Red: hace un GET al ``dataset.stac.json`` público y parsea el ``href``.
    Ni el endpoint, ni el bucket (`mdl-arco-time-043`) ni el sufijo de versión
    se hardcodean: salen de la URL del ``href``. Si Copernicus mueve el bucket
    a otro endpoint S3, esto sigue funcionando; :data:`S3_ENDPOINT` queda solo
    como referencia del endpoint conocido al 2026-12-14.

    Raises
    ------
    KeyError
        Si la versión no trae el asset pedido.
    ValueError
        Si el ``href`` no tiene forma de URL S3 ``https://<host>/<bucket>/<key>``.
    """
    with urllib.request.urlopen(stac_dataset_url(version), timeout=60) as r:
        doc = json.load(r)
    href = doc["assets"][asset]["href"]
    parsed = urlparse(href)
    partes = parsed.path.lstrip("/").split("/", 1)
    if not parsed.netloc or len(partes) != 2 or not all(partes):
        raise ValueError(f"href STAC inesperado para {version}/{asset}: {href!r}")
    bucket, key = partes
    return f"{parsed.scheme}://{parsed.netloc}", bucket, key


def open_asset(version: str, asset: str = "timeChunked"):
    """Abre un asset zarr del producto 300 m como ``xarray.Dataset`` (lazy).

    Requiere ``xarray``, ``zarr`` 2.x y ``s3fs`` (extras ``sci`` + ``io``).
    Acceso anónimo: sin credenciales. No se usa ``ls`` (ListObjects está
    denegado para anónimo en este bucket); el acceso es por objeto conocido
    vía ``consolidated=True``.
    """
    try:
        import s3fs
        import xarray as xr
    except ImportError as exc:  # pragma: no cover - depende del entorno
        raise ImportError(
            "open_asset requiere xarray, zarr<3 y s3fs: pip install -e '.[sci,io]'"
        ) from exc

    endpoint, bucket, key = resolve_asset(version, asset)
    fs = s3fs.S3FileSystem(anon=True, client_kwargs={"endpoint_url": endpoint})
    return xr.open_zarr(fs.get_mapper(f"{bucket}/{key}"), consolidated=True)


def measure_box(
    ds,
    site: SiteBox,
    month: str | None = None,
) -> tuple[np.ndarray, np.ndarray | None, CoverageStats]:
    """Recorta ``site`` en ``month`` (default: mes del evento) y mide cobertura.

    ``ds`` es un ``xarray.Dataset`` del producto (duck-typing: solo se usa
    ``.sel(latitude=slice, longitude=slice)``). Devuelve ``(chl, flags, stats)``
    con los arrays recortados, listos para remapear o graficar.

    Raises
    ------
    KeyError
        Si ``month`` no está en el eje temporal (la serie MY 300 m parte en
        2016-04: pedir 2016-03 es un error del llamante, no un dato vacío).
    """
    mes = month or site.mes_evento
    ventana = ds.sel(
        latitude=slice(site.lat_min, site.lat_max),
        longitude=slice(site.lon_min, site.lon_max),
    ).sel(time=f"{mes}-01")
    chl = ventana["CHL"].values
    flags = ventana["flags"].values if "flags" in ventana else None
    return chl, flags, coverage_stats(chl, flags)
