# ADR-02 — Sin aprendizaje supervisado

**Estado:** Aceptada · **Fecha:** 2026-12-14

## Contexto

Hay **tres eventos** documentados con datos utilizables: Reloncaví 2016, Comau 2021 y Magallanes 2026. Un clasificador supervisado con tres positivos no se puede entrenar ni validar: cualquier métrica sería una descripción del conjunto de entrenamiento disfrazada de evaluación.

El atractivo de un modelo supervisado es real —es lo que un entrevistador espera ver— pero produciría un número que no significa nada.

## Decisión

1. **Detección de anomalías** como núcleo: z-score robusto sobre `log10(CHL + 0.1)`, con mediana y MAD en vez de media y desviación estándar.
2. **Reglas transparentes** para pasar de anomalía a nivel (Normal / Vigilancia / Alerta), con pesos en YAML versionado.
3. **Isolation Forest** solo como contraste exploratorio, nunca como motor del índice.
4. **Evaluación por casos y por carga de alertas**, no por AUC.

## Consecuencias

- El índice es **explicable**: se puede decir qué variable empujó el nivel. Eso vale más que dos decimales de AUC para un usuario real.
- No se reportan métricas de clasificación. Se reporta recall por evento, lead time, carga de alertas y acierto espacial.
- Si la señal no aparece, **se publica el resultado negativo**. Un "no funcionó, y aquí está por qué" es un entregable legítimo.
