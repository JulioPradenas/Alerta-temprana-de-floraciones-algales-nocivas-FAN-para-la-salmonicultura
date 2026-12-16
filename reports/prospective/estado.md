# Registro prospectivo 2026–27 — estado

**Pre-registro:** `docs/protocolo_prospectivo.md` · SHA-256 `89fe5e5b2e12…` · **Inicio:** 2026-12-21 · **Cierre tentativo:** 2027-05-31.

> El registro evalúa un **nowcast concurrente**. No es una alerta temprana, no ajusta umbrales y no implica que la ausencia de un reporte oficial sea ausencia de evento.

## Estado

Aún no hay emisiones prospectivas registradas (la primera es la del **2026-12-21**). La emisión 2026-12-14 es línea base y no se incluye.

## Desenlaces oficiales

Sin eventos etiquetados en `eventos_oficiales.csv`. No se calcula sensibilidad concurrente ni tasa de señales sin reporte. Las etiquetas deben agregarse con URL, fecha, ACS y cita; un reporte ausente no se trata como negativo.

## Cómo se actualiza

`scripts/record_prospective_log.py` agrega una fila por sitio y emisión a `prospective-log-2026-27.csv` en el release de datos; el workflow semanal lo descarga, añade la emisión y lo vuelve a publicar. El protocolo y las métricas están en `docs/protocolo_prospectivo.md`.
