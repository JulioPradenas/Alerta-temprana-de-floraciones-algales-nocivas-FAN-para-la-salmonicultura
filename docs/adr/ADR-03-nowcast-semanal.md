# ADR-03 — Alerta semanal en fiordos, y se llama nowcast

**Estado:** Aceptada · **Fecha:** 2026-12-14

## Contexto

"Alerta temprana" evoca un pronóstico con días de anticipación. Lo que los datos permiten es distinto: el 300 m llega con ~2 meses de retraso en modo MY y el 4 km diario con ~8 días. Un "pronóstico a 14 días" construido sobre eso sería una promesa que el pipeline no puede cumplir.

## Decisión

- **Frecuencia: semanal**, con corte los lunes.
- **Horizonte declarado: 1–14 días**, pero entendido como *ventana de vigilancia*, no como pronóstico meteorológico.
- **Nombre: nowcast**, no forecast. El README, el dashboard y el boletín usan esa palabra.
- El nivel **Alerta** es el único que se registra como evento en el scoreboard.

## Consecuencias

- Se evita la crítica obvia ("esto no predice nada"): el producto no afirma predecir.
- La ventana de lead time se mide empíricamente en el backtest y se reporta tal cual, incluso si es de 0 días.
- Un horizonte semanal es compatible con la operación real de un centro, que necesita decidir muestreos y maniobras con días, no con horas.
