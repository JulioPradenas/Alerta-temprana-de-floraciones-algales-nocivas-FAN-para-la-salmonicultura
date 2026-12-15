# C3 — Latencia del feed diario NRT 4 km

**Medido:** 2026-12-14T23:06:30.516157+00:00 · **Producto:** `OCEANCOLOUR_GLO_BGC_L4_NRT_009_102` · **Criterio:** `docs/protocolo_spike.md` (descarga OK y latencia observada ≤ 3 días)

## Resultado

| Feed | STAC `end_datetime` | Eje zarr (días) | Último día | Último con datos (Comau) | Latencia observada | ¿Pasa ≤ 3 días? |
|---|---|---|---|---|---|---|
| NRT diario 4 km | 2026-12-13 (declarada 1.96 d) | 1170 (2023-10-01 → 2026-12-13) | 2026-12-13 | 2026-12-13 | **1.96 días** | ✅ |
| MY diario 4 km (referencia) | 2026-12-06 (declarada 8.96 d) | 10684 (1997-09-06 → 2026-12-06) | 2026-12-06 | 2026-12-06 | **8.96 días** | ❌ |

**Decisión: GO.** El NRT diario llega con 1.96 días de latencia observada al instante de la medición
(2026-12-14T23:06:30.516157+00:00), bajo el umbral de 3 días. Es el feed que alimenta
el modo sombra en S1.

## El chequeo que importa: lo declarado vs lo real

La lección de C2 fue no fiarse del metadato: la reprocesión 202611
declaraba una serie completa pero traía abr/jul-2016 a cero. Acá se
verificaron las dos cosas por separado:

- **Declarado (STAC):** `end_datetime` = 2026-12-13 (latencia 1.96 días).
- **Real (zarr):** el eje temporal termina el 2026-12-13 y ese
  día tiene 1170 pasos desde 2023-10-01; el último día tiene píxeles
  válidos en el recuadro Comau (control).
- **Coinciden:** sí — STAC y último dato real caen el mismo día en el NRT, y también en el MY de referencia.

O sea: a diferencia de C2, acá el metadato no miente. Pero el chequeo
queda en tests (`tests/test_copernicus.py`, capa `network`) y en este
script: si una actualización futura declara un fin reciente con el
zarr vacío o atrasado, la latencia observada lo delata.

## Comparación con la alternativa (MY diario)

El MY diario 4 km de referencia llega a 2026-12-06 con 8.96 días de latencia — fuera del umbral
de 3 días, tal como anticipa el protocolo («falla C3 ⇒ arrancar con MY
y latencia ~8 días»). Esa ruta queda descartada por evidencia, no por
supuesto: el pipeline de S1 usa el NRT.

## Definición y método

`latencia = medido_a − ultimo_dia_con_datos`, en días fraccionarios,
con un único instante de medición para ambos feeds (es el reloj de
esta corrida, no el del servidor). «Con datos» = ≥ 1 píxel `CHL` finito
en el recuadro Comau (`SITIOS_ANCLA['comau']`), retrocediendo hasta
31 días desde el fin del eje. El recuadro de control importa: un feed
puede declarar un fin reciente y aun así no tener datos en el fiordo.

El dataset correcto del producto NRT es el diario
`gapfree-multi-4km_P1D`; el `multi-4km_P1M` del mismo producto es
mensual y no sirve para latencia diaria (trampa de nombre, fijada en
`fan_risk.ingest.copernicus.DATASET_NRT_DIARIO`).

## Restricciones aceptadas

1. **La latencia es un mínimo, no una garantía.** Que hoy llegue en
   ~2 días no fija el peor caso: el modo sombra debe tolerar huecos de
   varios días (nubosidad/fallas de downlink) sin leer «sin bloom».
2. **`end_datetime` es declaración, no evidencia.** Se re-verifica contra
   el último paso con datos en cada corrida, como en C2.
3. **El chunk diario se descarga entero al medir.** En S1 la ingesta debe
   pedir solo la ventana del sitio, no el zarr global.

## Evidencias

- `reports/spike/C3_latency.csv` — 2 filas (NRT + MY de referencia) con
  fin declarado, eje, último día con datos y ambas latencias.
- Regenerable: `python scripts/c3_latency.py` (requiere red; zarr anónimo).
- Tests: `tests/test_copernicus.py` (lógica pura siempre; red con `-m network`).

**Qué cambia en S1:** el feed operativo del modo sombra es el NRT diario
4 km (bucket `mdl-arco-time-044`, resuelto vía STAC). El MY queda para el
backtest histórico 300 m (C2), con su versión fijada en `202211`.
