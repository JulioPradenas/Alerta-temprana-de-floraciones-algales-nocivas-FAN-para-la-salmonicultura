# Guion del video demo — 3 minutos (E8.3)

**Estado:** guion y checklist listos; **video no grabado**. La grabación debe hacerla el autor con su voz; no se incluye audio sintético ni se simula una demo.

## Objetivo

Mostrar en 3 minutos: (1) la pregunta y el resultado negativo, (2) el monitor semanal,
(3) el catálogo con citas, y (4) la reproducibilidad. Tono: honesto, técnico y directo.

## Estructura

| Tiempo | Plano / pantalla | Narración sugerida |
|---|---|---|
| 0:00–0:20 | Slide de título: “Monitor semanal FAN — un resultado negativo que cambió el producto” | “Quería saber si datos satelitales abiertos podían anticipar una FAN 7–14 días. El backtest dijo que no con estos datos y esta regla; documenté el no-go y cambié el producto.” |
| 0:20–0:55 | `reports/backtest.md`, tabla de eventos y métricas | “El backtest as-of tiene 12.012 sitio-semanas y tres eventos. La regla de alerta dio 0 de 3 en la ventana; la carga fuera de eventos fue 1,08 %. No ajusté umbrales después.” |
| 0:55–1:15 | Caso Magallanes y la línea de tiempo; tabla de eventos | “Magallanes tuvo z de 2 a 3,75 a once días, pero la persistencia de dos semanas la dejó en vigilancia y la alerta salió cuatro días antes. El caso de 2016 además me obligó a corregir la fecha a febrero–marzo.” |
| 1:15–1:55 | Dashboard: mapa, resumen por ACS, tabla semanal | “El producto vigente es un monitor semanal: 21 centros, estado descriptivo, cobertura, ventana de cada fuente y frescura. Al corte del 14 de diciembre hay 7 centros con anomalía moderada, 11 sin anomalía y 3 sin dato. No es alerta oficial ni predicción.” |
| 1:55–2:20 | Fichas de evento y tarjeta de resultado negativo | “El dashboard muestra el resultado negativo del backtest y las fichas del catálogo revisado. La sección de metodología deja explícitas las latencias: CHL ~8 días, ERA5 5 días y física 60 días asumidos.” |
| 2:20–2:40 | Terminal: `update_monitor_weekly.py`; manifiesto con hashes | “El boletín y el dashboard se regeneran con un comando. El manifiesto guarda el hash del protocolo y de los artefactos; no hay scheduler externo instalado, así que se ejecuta localmente.” |
| 2:40–3:00 | Catálogo: 33 fragmentos / 10 fuentes; cierre con repo y disclaimer | “El catálogo exige cita textual por campo y lo evalué con un golden set de 20 fragmentos: F1 1,00. Todo está en el repo, con límites visibles. No es una alerta oficial.” |

## Checklist de grabación

1. Abrir `reports/dashboard/index.html` en el navegador (archivo local, 100 % estático).
2. Tener abiertos `reports/backtest.md` y `reports/s8_entrega.md` para los cortes.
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
