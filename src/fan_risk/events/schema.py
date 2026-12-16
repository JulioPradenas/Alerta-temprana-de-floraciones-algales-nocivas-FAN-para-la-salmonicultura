"""Esquema y validación del catálogo de eventos (S5, ADR-06).

Regla central: si un campo tiene valor, debe existir una cita textual en un
fragmento del corpus. La cita se valida contra el texto normalizado del
fragmento; no se aceptan valores sin respaldo.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

__all__ = [
    "Cita",
    "EVIDENCE_FIELDS",
    "EventRecord",
    "normalizar_texto",
    "validar_citas",
]

EVIDENCE_FIELDS = (
    "taxon",
    "tipo",
    "fecha_inicio",
    "fecha_fin",
    "fecha_reporte",
    "precision_fecha",
    "region",
    "comuna",
    "acs",
    "centros",
    "toneladas",
    "definicion_toneladas",
    "celulas_max",
    "umbral_referencia",
)


def normalizar_texto(texto: str) -> str:
    """Colapsa espacios y saltos de línea para comparar citas."""
    return " ".join(str(texto).split())


class Cita(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fragment_id: str = Field(min_length=1)
    cita: str = Field(min_length=3)


class EventRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(min_length=1)
    taxon: str | None = None
    tipo: Literal["bloom", "mortalidad", "declaracion"] | None = None
    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    fecha_reporte: date | None = None
    precision_fecha: Literal["dia", "mes", "periodo"] | None = None
    region: str | None = None
    comuna: str | None = None
    acs: list[str] = Field(default_factory=list)
    centros: list[str] = Field(default_factory=list)
    toneladas: float | None = None
    definicion_toneladas: Literal["retiradas", "mortalidad_estimada", "biomasa_afectada"] | None = (
        None
    )
    celulas_max: float | None = None
    umbral_referencia: float | None = None
    fuente_url: list[str] = Field(default_factory=list)
    cita_verbatim: str | None = None
    confianza: Literal["alta", "media", "baja"] | None = None
    revision_humana: bool = False
    citas: dict[str, Cita] = Field(default_factory=dict)


def _tiene_valor(valor: object) -> bool:
    if valor is None:
        return False
    if isinstance(valor, (list, tuple, dict, str)):
        return len(valor) > 0
    return True


def validar_citas(record: EventRecord, fragmentos: dict[str, str]) -> list[str]:
    """Devuelve errores de evidencia; lista vacía si el registro es auditable."""
    errores: list[str] = []
    for campo in EVIDENCE_FIELDS:
        if _tiene_valor(getattr(record, campo)) and campo not in record.citas:
            errores.append(f"{record.event_id}: campo '{campo}' sin cita")
    for campo, cita in record.citas.items():
        if cita.fragment_id not in fragmentos:
            errores.append(f"{record.event_id}: cita de '{campo}' usa fragmento inexistente")
            continue
        if normalizar_texto(cita.cita) not in normalizar_texto(fragmentos[cita.fragment_id]):
            errores.append(
                f"{record.event_id}: la cita de '{campo}' no aparece en {cita.fragment_id}"
            )
    if record.cita_verbatim and not any(
        normalizar_texto(record.cita_verbatim) in normalizar_texto(texto)
        for texto in fragmentos.values()
    ):
        errores.append(f"{record.event_id}: cita_verbatim no aparece en el corpus")
    return errores
