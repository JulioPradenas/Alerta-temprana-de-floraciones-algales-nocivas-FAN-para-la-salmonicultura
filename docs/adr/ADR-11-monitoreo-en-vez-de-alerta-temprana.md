# ADR-11 — Pivote de alerta temprana a monitor semanal y estudio de factibilidad

**Estado:** Aceptada · **Fecha:** 2026-12-16

## Contexto

El backtest as-of de S4 (`reports/backtest.md`) evaluó el índice v0 contra tres
eventos (Reloncaví 2016, Comau 2021, Magallanes 2026) con latencias reales y
climatología de años previos. El nivel Alerta no apareció en la ventana
pre-registrada de 7–14 días en ninguno de los tres eventos evaluables (0/3).
El baseline “solo clorofila” da el mismo resultado porque la alerta v0 depende
solo de CHL; los precursores solo modifican `vigilancia`. Magallanes mostró una
anomalía fuerte a 11 días, pero la persistencia de dos semanas la convirtió en
alerta recién 4 días antes.

## Decisión

1. Se acepta el no-go de alerta temprana para el índice v0. No se ajustan
   umbrales ni persistencia para hacerlo pasar.
2. El borrador de protocolo de alerta temprana (`docs/protocolo_piloto.md`) no
   se publica ni se ejecuta; queda como antecedente histórico.
3. El producto vigente es el **Monitor semanal FAN** (`docs/protocolo_monitoreo.md`):
   barrido semanal de condiciones observadas (nowcast) con latencias explícitas.
4. El backtest se conserva como **estudio de factibilidad con resultado negativo**.
5. S5 (catálogo de eventos) se mantiene; S6 (dashboard/boletín) se reorienta a
   monitoreo; S7 (pricing) queda exploratorio o se recorta; S8 cierra con reporte
   técnico del negativo y release v1.0 sin promesa de alerta temprana.

## Consecuencias

- El dashboard y el boletín no usan “alerta temprana” como promesa; muestran
  estado observado, frescura y límites.
- No se reescriben resultados pasados ni se eliminan los informes S3/S4.
- Cualquier regla nueva (v2) debe pre-registrarse como hipótesis prospectiva y
  no presentarse como validación retrospectiva.
- El proyecto sigue siendo viable como monitor/nowcast y estudio de factibilidad;
  la alerta temprana a 7–14 días no está demostrada con los datos actuales.
