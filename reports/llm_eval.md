# Evaluación del extractor LLM — estado S5

**Fecha:** 16-dic-2026 · **Estado:** **no ejecutada** (E5.2/E5.3 pendientes)

## Motivo

`GEMINI_API_KEY` está vacía en `.env`. No se instaló un modelo local ni se llamó a otro proveedor. No se creó un golden set etiquetado a mano ni se calcularon F1 por campo. Por lo tanto, E5.2 (extractor con citas + Pydantic) y E5.3 (golden set + evaluación) **no están implementados/evaluados**; no hay resultados que presentar.

## Lo que sí quedó

- Corpus de 33 fragmentos de 10 fuentes (`reports/eventos/corpus.yaml`).
- Esquema Pydantic y validador de citas (`src/fan_risk/events/schema.py`).
- Catálogo curado de 3 eventos con citas por campo (`reports/eventos/event_catalog.yaml`, `reports/event_catalog.md`), en estado **borrador** y con `revision_humana=false`.
- Test de auditoría (`tests/test_event_catalog.py`): una cita debe existir y aparecer literalmente en el fragmento. La validación pasa para los 3 eventos.

## Qué haría falta para cerrar E5

1. Proveer `GEMINI_API_KEY` (o autorizar otro proveedor/modelo local).
2. Construir el golden set de 20–30 fragmentos con etiquetas humanas de los campos de ADR-06.
3. Implementar `src/fan_risk/llm/{extract,prompts,validate}.py` con:
   - extraction JSON estricto y Pydantic;
   - **sin cita textual ⇒ campo `null`**;
   - reintento con el error de validación como contexto y descarte tras N intentos;
   - caché por fragmento.
4. Medir F1 por campo (fechas, números, región) con umbral ≥ 0,90 y **cero campos sin respaldo**.
5. Revisión humana de las filas y publicación de `event_catalog.parquet` con `revision_humana=true`.

## Criterio de honestidad

El catálogo actual es una **curaduría manual auditable**, no un resultado de LLM. No debe presentarse como “LLM eval” ni como catálogo revisado. El pivote a monitor semanal no depende de cerrar esta evaluación, pero el entregable S5 sí queda incompleto hasta completar E5.2/E5.3/E5.4.
