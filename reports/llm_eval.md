# Evaluación del extractor LLM — S5 (E5.3)

**Fecha:** 2026-12-16T13:58:26 · **Modelo:** `gemini-3.5-flash-lite` · **Golden set:** 20 fragmentos con etiquetas manuales (sin revisión humana separada) (`reports/eventos/golden_set.yaml`)

## Resumen

- Fragmentos evaluados: **20**.
- Fallos de extracción tras reintentos: **0**.
- Llamadas totales al modelo (con reintentos): **29**.
- Campos no nulos con cita literal validada: **25**; campos sin respaldo: **0**.

## F1 por campo

| Campo | TP | FP | FN | TN | Precisión | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `taxon` | 6 | 0 | 0 | 14 | 1.00 | 1.00 | 1.00 |
| `fecha_inicio` | 4 | 0 | 0 | 16 | 1.00 | 1.00 | 1.00 |
| `fecha_fin` | 2 | 0 | 0 | 18 | 1.00 | 1.00 | 1.00 |
| `region` | 8 | 0 | 0 | 12 | 1.00 | 1.00 | 1.00 |
| `toneladas` | 5 | 0 | 0 | 15 | 1.00 | 1.00 | 1.00 |

**Umbral ADR-06 (F1 ≥ 0,90 en fechas, números y región):** **CUMPLE**.

El valor de F1 se calcula sobre slots (fragmento, campo): un valor ausente o distinto cuenta como FN y, si además se predice algo incorrecto, como FP. Los verdaderos negativos se reportan como TN.

## Fallos/reintentos

- `F05`: 1 error(es); último: Gemini HTTP 503: {
  "error": {
    "code": 503,
    "message": "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.",
    "status": "UNAVAILABLE"
  }
}

- `F06`: 1 error(es); último: Gemini HTTP 503: {
  "error": {
    "code": 503,
    "message": "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.",
    "status": "UNAVAILABLE"
  }
}

- `F10`: 1 error(es); último: Gemini HTTP 503: {
  "error": {
    "code": 503,
    "message": "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.",
    "status": "UNAVAILABLE"
  }
}

- `F11`: 4 error(es); último: Gemini HTTP 503: {
  "error": {
    "code": 503,
    "message": "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.",
    "status": "UNAVAILABLE"
  }
}

- `F12`: 1 error(es); último: Gemini HTTP 503: {
  "error": {
    "code": 503,
    "message": "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.",
    "status": "UNAVAILABLE"
  }
}

- `F26`: 1 error(es); último: Gemini HTTP 503: {
  "error": {
    "code": 503,
    "message": "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.",
    "status": "UNAVAILABLE"
  }
}


## Límites

- El golden set tiene etiquetas manuales (no revisadas por una persona) de 20 fragmentos; los campos sin respaldo explícito se etiquetan `null`. No es una evaluación de catálogo completo ni de eventos completos.
- El catálogo `reports/eventos/event_catalog.yaml` tiene revisión humana confirmada (`revision_humana=true`, 16-dic-2026); el golden set usa etiquetas manuales no revisadas por una persona aparte.
- Las citas se validan como subcadena literal del fragmento; la corrección semántica de la cita respecto del valor se evalúa indirectamente vía F1 y requiere revisión humana.
- El prompt pide no extraer fechas de procesos accesorios ni la región de destino de residuos; los resultados muestran cuánto se cumple.

## Predicciones

Predicciones crudas en `reports/eventos/llm_eval_predictions.json` (sin secretos).
