# ADR-05 — Modo sombra con protocolo pre-registrado

**Estado:** Aceptada · **Fecha:** 2026-12-14

## Contexto

Con tres eventos, cualquier resultado histórico es discutible: siempre se puede ajustar un umbral *después* de ver los datos hasta que el pasado calce. Es el problema clásico de los grados de libertad del analista, y en un proyecto de portafolio es exactamente lo que un evaluador técnico va a cuestionar.

## Decisión

1. Al cierre de S4 se publica `docs/protocolo_piloto.md` **con fecha y hash SHA-256**, fijando de antemano: área, unidad, variables, umbrales, definición de alerta, métricas y criterios de éxito.
2. Cada lunes se emite el boletín y se **archiva la predicción antes de conocer el desenlace** (`scoreboard/YYYY-MM-DD.parquet`).
3. Las predicciones pasadas **no se editan**. Los cambios de umbral generan una versión nueva del protocolo, fechada.
4. Cualquier cambio posterior al pre-registro se registra en el changelog con justificación.

## Consecuencias

- Convierte 3 casos retrospectivos en una **prueba prospectiva**, que es la única forma de validar con pocos eventos.
- Cuesta disciplina: hay que emitir aunque el resultado sea incómodo, y el cron corre igual los lunes sin señal.
- **Ese scoreboard honesto es lo que distingue un piloto de un demo.** Es también el argumento más fuerte en una entrevista.
- Si el piloto no acierta, el registro queda público igual. El valor está en el método, no en el hit rate.
