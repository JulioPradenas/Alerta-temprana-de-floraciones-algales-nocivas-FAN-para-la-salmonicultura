# Guion del video demo — 3 minutos (E8.3)

**Versión del guion:** v1.1.0 (17-dic-2026) · **Estado:** guion y checklist listos; **video no grabado**. La grabación debe hacerla el autor con su voz; no se incluye audio sintético ni se simula una demo.

## Objetivo

Mostrar en 3 minutos: (1) la pregunta y los dos resultados negativos —backtest original y evaluación ampliada pre-registrada—, (2) el monitor semanal con capa NRT, (3) el catálogo revisado con citas y (4) la reproducibilidad. Tono: honesto, técnico y directo.

## Estructura

| Tiempo | Plano / pantalla | Narración sugerida |
|---|---|---|
| 0:00–0:20 | Slide de título: “Monitor semanal FAN — un resultado negativo que cambió el producto” | “Quería saber si datos satelitales abiertos podían anticipar una FAN 7–14 días. El backtest dijo que no con estos datos y esta regla; documenté el no-go y cambié el producto.” |
| 0:20–0:50 | `reports/backtest.md` y `reports/evaluacion_ampliada/resultados.md` | “El backtest as-of original tiene 12.012 sitio-semanas y tres eventos: 0 de 3 alertas en la ventana. Después pre-registré y ejecuté una evaluación ampliada: 156 sitios, nueve eventos de mortalidad, 0 de 6 eventos nuevos con alerta; 0 de 9 con los originales. No ajusté umbrales.” |
| 0:50–1:10 | Caso Magallanes y línea de tiempo | “Magallanes tuvo z de 2 a 3,75 a once días, pero la persistencia de dos semanas la dejó en vigilancia y la alerta salió cuatro días antes, fuera de la ventana. El caso de 2016 además me obligó a corregir la fecha a febrero–marzo.” |
| 1:10–1:45 | Dashboard: mapa, resumen por ACS, tabla semanal; `reports/operacion_nrt.md` | “El producto vigente es un monitor semanal: 21 centros, estado descriptivo, cobertura y frescura. Usa CHL 4 km NRT, con latencia medida de menos de dos días. Al corte del 14 de diciembre hay 7 centros con anomalía fuerte, 11 sin anomalía y 3 sin dato. No es alerta oficial ni predicción.” |
| 1:45–2:10 | Workflow semanal, Pages y `docs/protocolo_prospectivo.md` | “El monitor corre cada lunes en GitHub Actions: refresca la capa NRT, valida frescura, ejecuta tests y publica en Pages. Además hay un registro prospectivo pre-registrado, que empieza el 21 de diciembre; todavía no tiene emisiones.” |
| 2:10–2:35 | Catálogo: 10 eventos, 49 fragmentos, 16 fuentes; `reports/eventos/revision_ampliacion.md` | “El catálogo creció de tres a diez eventos revisados, con 49 fragmentos y 16 fuentes. Exige cita textual por campo; las siete fichas nuevas se cotejaron con notas oficiales. El extractor LLM mantiene F1 1,00 sobre los 20 fragmentos originales.” |
| 2:35–3:00 | Terminal: `update_monitor_weekly.py`; manifiesto con hashes y repo | “Todo está en la release v1.1 y se reproduce con los scripts: protocolo congelado, manifiesto con hashes, evaluación con tablas y límites visibles. Los casos son réplicas de la ACS y cuatro de los seis eventos usan fecha de reporte. No es una alerta oficial.” |

## Checklist de grabación

1. Abrir `reports/dashboard/index.html` en el navegador (archivo local, 100 % estático).
2. Tener abiertos `reports/backtest.md`, `reports/evaluacion_ampliada/resultados.md`, `reports/operacion_nrt.md`, `reports/event_catalog.md` y `reports/v1.1_entrega.md` para los cortes.
3. Grabar pantalla y voz; usar el texto de arriba como guion, no leer literalmente.
4. Exportar MP4 1080p; revisar que se escuche y que el dashboard se lea.
5. Guardar como `reports/video/demo_monitor_3min.mp4` y actualizar el enlace de release.
6. Añadir subtítulos en español si se publica en redes.

## Comando de verificación (no requiere red)

```bash
PYTHONPATH=src .venv/bin/python scripts/update_monitor_weekly.py
```

Las salidas que deben verse en el video son el dashboard y `reports/monitor_weekly_manifest.json`.
El video no reemplaza el informe ni el protocolo; es una pieza de comunicación.
