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

Criterio C3 (latencia NRT, medido el 2026-12-14)
-----------------------------------------------
El feed diario NRT 4 km (``..._nrt_l4-gapfree-multi-4km_P1D_202311``, bucket
``mdl-arco-time-044``) declaró ``end_datetime`` 2026-12-13 y su eje temporal
termina ese mismo día con datos en Comau: latencia ≈ 1,96 días a las
23:02 UTC del 14-dic-2026, **cumple ≤ 3 días**. El MY diario de referencia
(``..._my_l4-gapfree-multi-4km_P1D_202611``) llegó a 2026-12-06 (≈ 8,96
días). A diferencia de C2, acá STAC y dato coinciden — pero se verifican
ambos igual: ``end_datetime`` solo es una declaración. Ojo al elegir el
dataset: en el producto NRT el diario es ``gapfree-multi-4km_P1D``; el
``multi-4km_P1M`` es mensual.
"""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime
from urllib.parse import urlparse

import numpy as np

__all__ = [
    "PRODUCT_ID",
    "DATASET_BASE",
    "STAC_BASE",
    "S3_ENDPOINT",
    "VERSIONES_CONOCIDAS",
    "UMBRAL_C2",
    "PRODUCT_ID_NRT",
    "DATASET_NRT_DIARIO",
    "DATASET_MY_DIARIO",
    "UMBRAL_C3_DIAS",
    "LatencyReport",
    "SiteBox",
    "CoverageStats",
    "SITIOS_ANCLA",
    "coverage_stats",
    "passes_c2",
    "stac_dataset_url",
    "resolve_asset",
    "open_asset",
    "measure_box",
    "fetch_stac",
    "latency_days",
    "last_valid_day",
    "passes_c3",
    "build_latency_report",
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

#: Producto NRT y sus datasets diarios de plankton (criterio C3). Ojo: el
#: diario es ``gapfree-multi-4km_P1D``; el ``multi-4km_P1M`` del mismo
#: producto es mensual y no sirve para latencia diaria.
PRODUCT_ID_NRT = "OCEANCOLOUR_GLO_BGC_L4_NRT_009_102"
DATASET_NRT_DIARIO = "cmems_obs-oc_glo_bgc-plankton_nrt_l4-gapfree-multi-4km_P1D"
DATASET_MY_DIARIO = "cmems_obs-oc_glo_bgc-plankton_my_l4-gapfree-multi-4km_P1D"

#: Umbral GO del criterio C3 (``docs/protocolo_spike.md``): latencia ≤ 3 días.
UMBRAL_C3_DIAS = 3.0


@dataclass(frozen=True)
class LatencyReport:
    """Latencia declarada (STAC) vs observada (último dato real) de un feed diario."""

    etiqueta: str
    product_id: str
    dataset_id: str
    stac_end: datetime | None
    """``end_datetime`` del STAC (UTC, medianoche). Puede ser ``None``."""
    n_time: int
    first_day: str
    last_day_axis: str
    """Primer y último paso del eje temporal del zarr, ``YYYY-MM-DD``."""
    last_valid_day: str | None
    """Último día con ≥1 píxel válido en el recuadro de control, o ``None``."""
    measured_at: datetime
    """Instante de la medición (UTC, con tzinfo)."""
    latency_stac_days: float
    """``measured_at - stac_end`` en días. ``nan`` si no hay ``stac_end``."""
    latency_observed_days: float
    """``measured_at - last_valid_day`` en días. ``nan`` si no hay dato válido."""

    @property
    def declared_and_observed_agree(self) -> bool:
        """``True`` si STAC y el eje temporal terminan el mismo día."""
        if self.stac_end is None:
            return False
        return self.stac_end.date().isoformat() == self.last_day_axis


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
#: *Pseudochattonella* fue ahí, no en Chiloé); Magallanes cubre los centros
#: 43A/43B de Multiexport Patagonia en Seno Taraba, comuna de Natales. El
#: recuadro de Magallanes se corrigió el 2026-12-14 al cerrar C4: la primera
#: medición usó como proxy el Seno Skyring, pero las coordenadas reales de los
#: centros (SUBPESCA) están en Seno Taraba, ~1,8° al norte y ~1,8° al oeste.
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
        nombre="Magallanes 43A/43B (Seno Taraba)",
        lat_min=-52.05,
        lat_max=-51.80,
        lon_min=-73.60,
        lon_max=-73.35,
        mes_evento="2026-10",
        fuente=(
            "Centros ACS 43A/43B en Seno Taraba, comuna de Natales "
            "(SUBPESCA, concesiones de acuicultura de salmones; C4)."
        ),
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


def stac_dataset_url(
    version: str,
    product_id: str = PRODUCT_ID,
    dataset_base: str = DATASET_BASE,
) -> str:
    """URL del ``dataset.stac.json`` de una versión de un dataset arco."""
    return f"{STAC_BASE}/metadata/{product_id}/{dataset_base}_{version}/dataset.stac.json"


def fetch_stac(
    product_id: str,
    dataset_id: str,
) -> dict:
    """Descarga y parsea un ``dataset.stac.json`` (red, sin autenticación).

    ``dataset_id`` es el ``id`` completo del ítem (con sufijo de versión),
    p. ej. ``cmems_obs-..._P1D_202311``.
    """
    url = f"{STAC_BASE}/metadata/{product_id}/{dataset_id}/dataset.stac.json"
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)


def resolve_asset(
    version: str | None = None,
    asset: str = "timeChunked",
    *,
    product_id: str = PRODUCT_ID,
    dataset_base: str = DATASET_BASE,
    dataset_id: str | None = None,
) -> tuple[str, str, str]:
    """Resuelve ``(endpoint, bucket, key)`` del asset en el bucket arco, vía STAC.

    Red: hace un GET al ``dataset.stac.json`` público y parsea el ``href``.
    Ni el endpoint, ni el bucket (`mdl-arco-time-043`) ni el sufijo de versión
    se hardcodean: salen de la URL del ``href``. Si Copernicus mueve el bucket
    a otro endpoint S3, esto sigue funcionando; :data:`S3_ENDPOINT` queda solo
    como referencia del endpoint conocido al 2026-12-14.

    Se puede llamar de dos formas equivalentes: con ``version`` (se arma el
    ``dataset_id`` desde ``product_id``/``dataset_base``) o con ``dataset_id``
    completo. La segunda es la que usa el feed diario NRT de C3, cuyo sufijo
    de versión no sigue el patrón mensual del 300 m.

    Raises
    ------
    KeyError
        Si la versión no trae el asset pedido.
    ValueError
        Si el ``href`` no tiene forma de URL S3 ``https://<host>/<bucket>/<key>``.
    """
    if dataset_id is None:
        if version is None:
            raise ValueError("resolve_asset requiere version o dataset_id")
        dataset_id = f"{dataset_base}_{version}"
    doc = fetch_stac(product_id, dataset_id)
    href = doc["assets"][asset]["href"]
    parsed = urlparse(href)
    partes = parsed.path.lstrip("/").split("/", 1)
    if not parsed.netloc or len(partes) != 2 or not all(partes):
        raise ValueError(f"href STAC inesperado para {dataset_id}/{asset}: {href!r}")
    bucket, key = partes
    return f"{parsed.scheme}://{parsed.netloc}", bucket, key


def open_asset(
    version: str | None = None,
    asset: str = "timeChunked",
    *,
    product_id: str = PRODUCT_ID,
    dataset_base: str = DATASET_BASE,
    dataset_id: str | None = None,
):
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

    endpoint, bucket, key = resolve_asset(
        version,
        asset,
        product_id=product_id,
        dataset_base=dataset_base,
        dataset_id=dataset_id,
    )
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


def _parse_stac_end(doc: dict) -> datetime | None:
    """Extrae ``properties.end_datetime`` del STAC como ``datetime`` UTC aware."""
    raw = (doc.get("properties") or {}).get("end_datetime")
    if not raw:
        return None
    dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def latency_days(reference: datetime, measured_at: datetime) -> float:
    """Días entre ``reference`` y ``measured_at`` (puede ser fraccionario)."""
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=UTC)
    if measured_at.tzinfo is None:
        measured_at = measured_at.replace(tzinfo=UTC)
    return (measured_at - reference).total_seconds() / 86400.0


def passes_c3(days: float) -> bool:
    """``True`` si la latencia (días) cumple el umbral GO de C3 (≤ 3)."""
    return bool(days == days) and days <= UMBRAL_C3_DIAS  # nan != nan -> False


def last_valid_day(ds, site: SiteBox, *, max_lookback: int = 31) -> str | None:
    """Último día (retrocediendo desde el fin del eje) con ≥1 píxel válido en ``site``.

    Recorre hacia atrás como máximo ``max_lookback`` pasos y devuelve el día
    ``YYYY-MM-DD`` del primer paso con datos, o ``None`` si ninguno los tiene.
    El recuadro de control importa: un feed puede declarar un fin reciente y
    aun así no tener datos en el fiordo (la lección de C2).
    """
    times = ds["time"].values
    if len(times) == 0:
        return None
    box = ds.sel(
        latitude=slice(site.lat_min, site.lat_max),
        longitude=slice(site.lon_min, site.lon_max),
    )
    for i in range(len(times) - 1, max(-1, len(times) - 1 - max_lookback), -1):
        ventana = box.sel(time=times[i])["CHL"].values
        if np.isfinite(np.asarray(ventana, dtype="float64")).any():
            return str(times[i])[:10]
    return None


def build_latency_report(
    etiqueta: str,
    product_id: str,
    dataset_id: str,
    measured_at: datetime,
) -> LatencyReport:
    """Mide un feed diario: STAC ``end_datetime`` vs último dato real (red).

    Abre el zarr ``timeChunked``, lee el eje temporal completo y busca el
    último día con datos en el recuadro Comau (:data:`SITIOS_ANCLA`). Las dos
    latencias (declarada y observada) se calculan contra el mismo
    ``measured_at`` para que sean comparables.
    """
    doc = fetch_stac(product_id, dataset_id)
    stac_end = _parse_stac_end(doc)
    ds = open_asset(product_id=product_id, dataset_id=dataset_id)
    try:
        times = ds["time"].values
        anchor = SITIOS_ANCLA["comau"]
        valid = last_valid_day(ds, anchor)
    finally:
        ds.close()

    obs = float("nan")
    if valid is not None:
        obs = latency_days(datetime.fromisoformat(f"{valid}T00:00:00+00:00"), measured_at)
    return LatencyReport(
        etiqueta=etiqueta,
        product_id=product_id,
        dataset_id=dataset_id,
        stac_end=stac_end,
        n_time=int(len(times)),
        first_day=str(times[0])[:10] if len(times) else "",
        last_day_axis=str(times[-1])[:10] if len(times) else "",
        last_valid_day=valid,
        measured_at=measured_at,
        latency_stac_days=(latency_days(stac_end, measured_at) if stac_end else float("nan")),
        latency_observed_days=obs,
    )
