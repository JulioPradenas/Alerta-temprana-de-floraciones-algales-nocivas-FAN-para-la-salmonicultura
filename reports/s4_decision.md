# Decisión S4 — pivote de alerta temprana a monitor semanal

**Fecha:** 16-dic-2026 · **Estado:** decidido · **Evidencia:** `reports/backtest.md`, `reports/backtest_asof_*.csv`, `docs/protocolo_piloto.md` (borrador histórico)

## Decisión

1. **No-go para alerta temprana v0.** El backtest as-of no cumple el criterio pre-registrado: **0/3 eventos evaluables con alerta en la ventana de 7–14 días** (Reloncaví 2016, Comau 2021, Magallanes 2026). No se ajustan umbrales ni persistencia para hacerlo pasar.
2. **No se publica ni ejecuta** el protocolo v1.0 de alerta temprana con modo sombra. El borrador queda como antecedente histórico en `docs/protocolo_piloto.md`.
3. **Producto vigente:** **Monitor semanal FAN**, un barrido semanal de condiciones observadas (nowcast) con latencias explícitas y sin promesa de anticipación. Se documenta en `docs/protocolo_monitoreo.md`.
4. **Estudio de factibilidad con resultado negativo:** se conserva el backtest as-of como evidencia central. La conclusión es que la alerta temprana a 7–14 días no está validada con los datos y la regla disponibles; no es una prueba de imposibilidad del problema FAN.
5. El producto se publica como **monitoreo/observación**, nunca como alerta operacional ni pronóstico. El lenguaje de “alerta temprana” queda reservado para describir la hipótesis evaluada y descartada.

## Por qué

- **0/3 eventos** con alerta en la ventana primaria. El baseline “solo clorofila” da el mismo resultado (0/3) porque la alerta v0 depende solo de CHL; los precursores solo cambian `vigilancia`.
- **Magallanes 2026** mostró `z_chl` 2,18–3,75 a 11 días, pero la persistencia de 2 semanas la dejó en `vigilancia`; la alerta se emitió 4 días antes. Es una limitación de la regla, no un fallo de datos.
- **Resolución y latencia:** 4 km diario no ve bien fiordos; 300 m mensual llega con ~2 meses de latencia; el 4 km MY tiene ~8 días. Con 3 eventos no hay base para afirmar precisión.
- La carga de alertas fuera de eventos fue 91/8.388 = 1,08 % en 2017–2025, con 213 alertas as-of totales y concentración histórica en sitios del grupo Magallanes.

## Consecuencias operativas

| Área | Cambio |
|---|---|
| Producto | Pasa de “alerta temprana” a **monitor semanal/nowcast** con estados descriptivos y frescura de fuentes. |
| Protocolo | `docs/protocolo_monitoreo.md` v1.0 sustituye al borrador de alerta temprana. |
| Dashboard | `reports/dashboard/index.html` y boletín `reports/monitor_semanal.md`; sin etiqueta de alerta operacional. |
| S5 catálogo LLM | Se mantiene: es necesario para el estudio de factibilidad y el reporte, y es independiente del modo sombra. |
| S6 producto | Dashboard v1 y boletín se reorientan a monitoreo; no se promete alerta temprana. |
| S7 pricing | Se vuelve exploratorio o se recorta: no hay señal validada que justifique un trigger. |
| S8 cierre | Reporte técnico con resultado negativo, límites y lecciones; release v1.0 honesta. |
| Datos | Prioridades: re-descargar 4 km posterior al 2026-06-18, medir latencia de física; precursores previos a 2016 y NRT 300 m quedan como mejoras futuras. |

## Criterios de éxito del pivote

- Dashboard reproducible con los 21 centros C4, mapa, barrido semanal, caso histórico y resultado negativo visible.
- Etiquetas y disclaimer claros: no es alerta oficial, no es alerta temprana validada, no imputa huecos.
- Latencias y fechas de corte visibles por fuente; estados descriptivos distintos de `alerta`.
- Informe de factibilidad reproducible con el resultado negativo y sin ajuste post hoc de umbrales.
- Cualquier regla nueva (v2) se define y pre-registra como hipótesis prospectiva separada.

## Qué no cambia

- El catálogo de eventos C4, los datos y el backtest as-of se conservan.
- La conclusión negativa no autoriza a declarar que el problema FAN no se pueda detectar; solo dice que esta regla y estos datos no lo demuestran.
- No se reescriben resultados pasados ni se eliminan los informes de S3/S4.

## Entregables del pivote (16-dic-2026)

- Protocolo vigente: `docs/protocolo_monitoreo.md`.
- Dashboard autocontenido: `reports/dashboard/index.html`.
- Boletín semanal: `reports/monitor_semanal.md`.
- Último corte por sitio: `data/processed/monitor_latest_site.parquet` (generado por `scripts/build_monitor_dashboard.py`).
- Estudio de factibilidad: `reports/backtest.md`.
