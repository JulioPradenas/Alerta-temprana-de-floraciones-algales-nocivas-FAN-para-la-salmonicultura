# 0 de 3: el backtest que me obligó a dejar de llamarlo “alerta temprana”

**Post técnico · borrador para publicar**

Durante este proyecto trabajé en un monitor de floraciones algales nocivas (FAN) para la salmonicultura chilena usando datos satelitales abiertos. La pregunta original era ambiciosa: **¿puede un índice de anomalías de clorofila anticipar una FAN entre 7 y 14 días?**

La respuesta, con los datos y la regla que probé, fue **no**.

El backtest as-of evaluó tres eventos: Reloncaví 2016, Comau 2021 y Magallanes 2026. El resultado principal fue **0 de 3 eventos evaluables con alerta en la ventana de 7–14 días**. La carga de alertas fuera de eventos fue **91 de 8.388 sitio-semanas (1,08 %)**. No ajusté umbrales para hacerlo pasar.

## Qué significa “as-of”

El backtest usó solo información que habría estado disponible en cada emisión semanal, con las latencias de cada fuente: CHL 4 km ~8 días, ERA5 5 días y física 60 días (supuesto). La climatología se construyó con años previos. La tabla final tiene **12.012 sitio-semanas** (21 centros × 572 emisiones semanales, 2016–2026), con la historia CHL 4 km 2011–2015 para evaluar 2016.

La regla v0 era simple: `alerta` si `z_chl ≥ 2` durante dos semanas consecutivas; `vigilancia` si `z_chl ≥ 1` o dos precursores fuertes. Los precursores podían dar contexto, pero la alerta dependía de CHL. Por eso el baseline “solo clorofila” también dio 0/3.

## Qué pasó en cada evento

- **Reloncaví 2016:** con la fecha documentada en el verano austral (febrero–marzo), la emisión de la ventana (2016-02-22) mostró `z_chl` de 0,22–0,40 en casos. El máximo entre enero y marzo fue 1,99; el primer `z≥2` en esos casos apareció en mayo–junio, después del evento.
- **Comau 2021:** sin alerta en la ventana. 
- **Magallanes 2026:** `z_chl` de 2,18–3,75 a 11 días, pero la regla exigía persistencia de dos semanas y quedó en `vigilancia`; la alerta se emitió **4 días antes** del evento, fuera de la ventana primaria.

Magallanes muestra el dilema: la señal estaba, pero la regla que habíamos definido no la convertía en alerta a tiempo. Cambiar el umbral después de verlo habría sido contar una historia distinta de la que el diseño pedía.

## Por qué lo importante es el diseño

Un resultado negativo bien medido es información. El proyecto tenía un criterio de éxito pre-registrado; no lo cumplió. La conclusión no es “las FAN no se pueden anticipar”, sino que **con estos datos, esta resolución y esta regla no se demuestra una alerta temprana a 7–14 días**.

El catálogo de eventos también trajo una corrección metodológica: las fuentes primarias sitúan Reloncaví 2016 en **febrero–marzo**, no en abril. La fecha anterior era una referencia de trabajo; corregirla no cambió el no-go, pero mostró que las etiquetas de un evento son parte del método, no un metadato.

## El pivote: monitor semanal, no alerta fallida

El producto vigente es un **monitor semanal/nowcast**: describe condiciones observadas con retraso, reporta frescura de fuentes y usa estados descriptivos (`sin_anomalia`, `anomalia_moderada`, `anomalia_fuerte`, `anomalia_fuerte_sostenida`, `sin_dato`). Al corte 2026-12-14 hay 7 centros con anomalía moderada, 11 sin anomalía y 3 sin dato.

No es una alerta oficial ni predice pérdidas. No lo presento como un “casi” de la alerta temprana: es un producto distinto, con otra pregunta y otros límites.

## Lo que quedó en el repositorio

- Backtest y estudio de factibilidad: `reports/backtest.md`.
- Dashboard: `reports/dashboard/index.html`.
- Protocolo del monitor: `docs/protocolo_monitoreo.md`.
- Catálogo de eventos con citas y extractor LLM evaluado: `reports/event_catalog.md` y `reports/llm_eval.md`.
- Repositorio: <https://github.com/JulioPradenas/fan-salmonicultura-chile>.

Sigo pensando que el problema FAN merece sistemas de monitoreo serios. Precisamente por eso me interesa no vender una alerta que el backtest no respaldó.

---

*Ejercicio independiente con datos abiertos. No es una alerta oficial ni reemplaza a IFOP, SERNAPESCA ni el monitoreo in-situ. La ausencia de anomalía no implica ausencia de riesgo.*
