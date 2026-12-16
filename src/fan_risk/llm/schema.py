"""Esquema de extracción por fragmento (E5.2) y validación de citas."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from fan_risk.events.schema import normalizar_texto

__all__ = [
    "FIELDS",
    "ExtraccionFragmento",
    "ValorNumero",
    "ValorTexto",
    "validar_extraccion",
]

FIELDS = ("taxon", "fecha_inicio", "fecha_fin", "region", "toneladas")
DATE_FIELDS = ("fecha_inicio", "fecha_fin")


class ValorTexto(BaseModel):
    model_config = ConfigDict(extra="forbid")

    valor: str = Field(min_length=1)
    cita: str = Field(min_length=3)


class ValorNumero(BaseModel):
    model_config = ConfigDict(extra="forbid")

    valor: float
    cita: str = Field(min_length=3)


class ExtraccionFragmento(BaseModel):
    """Salida del extractor para un fragmento; campo ausente = null."""

    model_config = ConfigDict(extra="forbid")

    taxon: ValorTexto | None = None
    fecha_inicio: ValorTexto | None = None
    fecha_fin: ValorTexto | None = None
    region: ValorTexto | None = None
    toneladas: ValorNumero | None = None


def validar_extraccion(
    extraccion: ExtraccionFragmento,
    texto: str,
    fecha_publicacion: str | None = None,
) -> list[str]:
    """Valida citas y tipos. La cita debe ser subtexto literal del fragmento."""
    errores: list[str] = []
    texto_norm = normalizar_texto(texto)
    for campo in FIELDS:
        valor = getattr(extraccion, campo)
        if valor is None:
            continue
        if not valor.cita.strip():
            errores.append(f"{campo}: cita vacía")
            continue
        if normalizar_texto(valor.cita) not in texto_norm:
            errores.append(f"{campo}: la cita no aparece literalmente en el fragmento")
        if campo in DATE_FIELDS:
            try:
                date.fromisoformat(str(valor.valor))
            except ValueError:
                errores.append(f"{campo}: fecha ISO inválida ({valor.valor!r})")
        elif campo == "toneladas":
            if float(valor.valor) < 0:
                errores.append(f"{campo}: tonelaje negativo")
        elif not str(valor.valor).strip():
            errores.append(f"{campo}: valor vacío")
    return errores
