# ADR-07 — Separar `risk_index` de `parametric_trigger`

**Estado:** Aceptada · **Fecha:** 2026-12-14

## Contexto

Es tentador usar el índice de riesgo como disparador de un pago. Pero un índice rico —muchas variables, pesos, umbrales ajustables— es **inútil como trigger**: nadie paga por un número que cambió porque alguien movió un peso en un YAML. Un trigger paramétrico tiene que ser fijo, simple, calculable por ambas partes y auditable por un tercero.

## Decisión

Se mantienen **dos objetos distintos**, documentados por separado:

| | `risk_index` | `parametric_trigger` |
|---|---|---|
| Propósito | Vigilancia y comunicación | Pago de un contrato |
| Complejidad | Rica, multivariable | Fija, 1–2 variables |
| Frecuencia | Semanal, actualizable | Definida ex ante, inmutable |
| Audiencia | Analista, operador | Asegurador, regulador |
| Fuente | Pipeline propio | Dato público e independiente |

Se evalúan **2–3 triggers alternativos**, del tipo: *"anomalía extrema de CHL en 8 días en una celda predefinida, umbral y ventana fijados ex ante, payout escalonado, periodo de espera y exclusiones"*.

Se reportan **frecuencia** (excedencias 1997–2026) y **severidad** (toneladas × precio/kg por escenario, como rango), más el **basis risk** de cada evento: ¿habría pagado? ¿cuánto frente a la pérdida real?

## Consecuencias

- El entregable de pricing es una **nota de diseño de 3–4 pp**, no un producto.
- **Descargo explícito:** no es un seguro, no es asesoría actuarial ni de inversión, no considera regulación CMF. Sin datos de pérdida por centro **no hay prima comercial defendible**, y así se dice.
- El basis risk es estructural y no un defecto: Mardones et al. (2021) muestra que la abundancia algal no correlaciona con la mortalidad, así que ningún trigger basado en clorofila puede pagar exactamente lo perdido.
