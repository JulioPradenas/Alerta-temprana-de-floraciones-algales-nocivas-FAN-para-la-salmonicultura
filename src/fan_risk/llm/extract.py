"""Extractor por fragmento con reintentos y validación de citas (E5.2)."""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from fan_risk.llm.client import DEFAULT_MODEL, llamar_gemini, parsear_json
from fan_risk.llm.prompts import construir_prompt
from fan_risk.llm.schema import ExtraccionFragmento, validar_extraccion


@dataclass
class ResultadoExtraccion:
    fragment_id: str
    extraccion: ExtraccionFragmento | None
    intentos: int
    errores: list[str] = field(default_factory=list)


def extraer_fragmento(
    fragment_id: str,
    texto: str,
    *,
    fecha_publicacion: str | None = None,
    model: str = DEFAULT_MODEL,
    max_attempts: int = 5,
    api_key: str | None = None,
) -> ResultadoExtraccion:
    base = construir_prompt(texto, fecha_publicacion)
    prompt = base
    errores: list[str] = []
    for intento in range(1, max_attempts + 1):
        try:
            respuesta = llamar_gemini(prompt, model=model, api_key=api_key)
            data = parsear_json(respuesta)
            extraccion = ExtraccionFragmento.model_validate(data)
            errs = validar_extraccion(extraccion, texto, fecha_publicacion)
            if errs:
                raise ValueError("; ".join(errs))
            return ResultadoExtraccion(fragment_id, extraccion, intento, errores)
        except Exception as exc:  # red de seguridad; se documenta el error y se reintenta
            detalle = str(exc)
            errores.append(detalle)
            prompt = (
                base
                + "\n\nTU RESPUESTA ANTERIOR NO PASÓ LA VALIDACIÓN:\n"
                + detalle
                + "\nDevuelve SOLO el JSON corregido, con citas literales del fragmento."
            )
            if intento < max_attempts:
                # La API devuelve 503 con frecuencia en horas de demanda; espera
                # de forma creciente. También da tiempo entre reintentos de JSON.
                time.sleep(min(2 ** (intento - 1), 8))
    return ResultadoExtraccion(fragment_id, None, max_attempts, errores)
