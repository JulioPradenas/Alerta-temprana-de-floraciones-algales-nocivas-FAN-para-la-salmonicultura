# ADR-09 — Marts en Parquet; BigQuery solo como demo opcional

**Estado:** Aceptada · **Fecha:** 2026-12-14

## Contexto

La ficha original del proyecto listaba BigQuery y Vertex AI. El sandbox gratuito de BigQuery tiene dos limitaciones que rompen un pipeline reproducible: **no permite DML** (nada de `INSERT`/`UPDATE`/`DELETE` sobre tablas existentes) y **las tablas expiran a los 60 días**. Un proyecto que depende de eso deja de funcionar en dos meses.

## Decisión

1. **Fuente de verdad: Parquet** particionado en disco, en `data/marts/`. Es local, versionable, reproducible y no expira.
2. **BigQuery: solo demo opcional**, con un script separado que carga una muestra y sirve para mostrar SQL. Nunca en la ruta crítica.
3. **Vertex AI: no se usa.** Gemini por API directa en free tier.
4. El pipeline corre con **Dagster local**; GitHub Actions hace CI, no orquestación de producción.

## Consecuencias

- El proyecto funciona sin tarjeta de crédito y sin fecha de vencimiento.
- Reproducibilidad completa: cualquiera clona, corre y obtiene lo mismo.
- Se pierde el "look enterprise" de BigQuery. Se compensa documentando que la decisión es deliberada y por qué —lo cual, en una entrevista, vale más que el logo.
- Si más adelante se necesita escala, el esquema Parquet migra a BigQuery sin rediseño.
