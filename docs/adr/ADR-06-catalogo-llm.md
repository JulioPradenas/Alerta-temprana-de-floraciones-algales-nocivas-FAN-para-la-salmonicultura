# ADR-06 — Catálogo de eventos extraído con LLM, con cita obligatoria

**Estado:** Aceptada · **Fecha:** 2026-12-14

## Contexto

Los eventos FAN están dispersos en notas de SERNAPESCA, boletines de IFOP, papers y prensa. Extraerlos a mano es lento y no escala a la temporada. Un LLM puede hacerlo, pero los LLM inventan cifras con fluidez, y una cifra inventada en un catálogo público destruye la credibilidad del proyecto completo.

## Decisión

1. **Esquema cerrado** con Pydantic: `event_id`, `taxon`, `tipo`, `fecha_inicio`, `fecha_fin`, `region`, `comuna`, `acs`, `centros`, `toneladas` + `definicion_toneladas`, `celulas_max` + `umbral_referencia`, `fuente_url`, `cita_verbatim`, `confianza`, `revision_humana`.
2. **Regla anti-alucinación:** todo campo requiere **cita textual** del documento fuente. Sin cita, el campo es `null`. No se permite inferencia.
3. **Validación y reintento:** si el JSON no valida, se reintenta con el error como contexto; tras N intentos el registro se descarta, no se "arregla".
4. **Golden set de 20–30 fragmentos** etiquetados a mano. Métricas por campo: F1 ≥ 0,90 en fechas, números y región; y **cero campos sin respaldo**.
5. **Revisión humana** de todo el catálogo antes de publicar (`revision_humana=true`).
6. El LLM **nunca calcula el índice**. Extrae y redacta; no modela.

## Consecuencias

- El catálogo es auditable: cada celda se puede rastrear a un párrafo.
- Más lento que una extracción libre, y con más `null`. Es el precio correcto.
- El golden set queda como activo reutilizable y como evidencia de rigor.
- Si un campo falta en la fuente, se publica como faltante: la ausencia también es información.
