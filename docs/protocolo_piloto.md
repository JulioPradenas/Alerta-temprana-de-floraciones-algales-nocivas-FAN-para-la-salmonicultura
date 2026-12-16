# Protocolo del piloto de alerta temprana en modo sombra — pre-registro (borrador histórico)

**Versión:** 1.0 (borrador) · **Estado:** HISTÓRICO — no publicado ni ejecutado tras el no-go de S4 (16-dic-2026) · **Sustituido por:** `docs/protocolo_monitoreo.md`

> **Decisión de pivote (16-dic-2026).** El backtest as-of de S4 no cumplió el criterio pre-registrado de alerta temprana (0/3 eventos evaluables con alerta a 7–14 días; ver `reports/backtest.md` y `reports/s4_decision.md`). Este borrador se conserva como antecedente de la hipótesis evaluada; el producto vigente es el **Monitor semanal FAN** descrito en `docs/protocolo_monitoreo.md` (ADR-11). No se publica con hash ni se usa para modo sombra de alerta temprana.

> Texto original conservado: este documento se congelaría al cierre de S4 (17-ene-2027). Cualquier cambio posterior se registra en el changelog como nueva versión fechada y justificada.

## 1. Objetivo

Estimar el **riesgo de un episodio FAN** en una celda/concesión de Los Lagos y Magallanes con horizonte de **1–14 días**, mediante un índice explicable, y someterlo a prueba prospectiva durante la temporada de otoño 2026-27 (**modo sombra**: se emite y archiva cada predicción antes de conocer el desenlace).

No se estima pérdida esperada, no se clasifica especie ni toxicidad.

## 2. Área y unidad

- **Desarrollo y validación:** Los Lagos (Reloncaví 2016, Comau 2021).
- **Prueba externa:** Magallanes (oct-2026).
- **Unidad:** sitio (centro de cultivo) y ACS, según el crosswalk SERNAPESCA (1.354 centros / 83 ACS). La lista cerrada de centros se publica en el repo (`dim_centro`).

## 3. Variables

CHL 300 m mensual (MY/NRT) · CHL 4 km diario (MY/NRT) · SST y anomalía · salinidad superficial · estratificación (Δdensidad 0–20 m) · viento (intensidad media diaria; ERA5 diario no trae rachas) · radiación (`ssrd`) · precipitación acumulada 7–14 d · MLD/corrientes como contexto. Fuentes: Copernicus Marine, ERA5/ERA5T, SERNAPESCA, IFOP.

## 4. Frecuencia y definición de alerta

- **Actualización:** semanal; corte los lunes.
- **Definición de alerta:** nivel **Alerta** del `risk_index` en el sitio. Solo ese nivel se registra como evento en el scoreboard.
- **Ventana de lead:** 1–14 días.
- **Umbrales:** valores numéricos de z, persistencia y pesos en YAML versionado (`config/index_v0.yaml`), fijados **ex ante** y citados por hash.

## 5. Métricas

| Métrica | Definición |
|---|---|
| Recall por evento | ¿Hubo alerta en la ACS afectada en los 7–14 días previos a la mortalidad reportada? |
| Lead time | Días entre la primera alerta y la primera mortalidad reportada |
| Carga de alertas | % de sitio-semana en vigilancia/alerta fuera de eventos (2015–2025) |
| Acierto espacial | % de celdas en alerta que contienen centros efectivamente afectados |
| Comparación | vs. baseline "solo clorofila", vs. variables individuales, vs. azar |
| Sensibilidad | Barrido de umbrales de z y de persistencia |

**No se reporta AUC ni accuracy** con n = 3. Se publica como estudio de casos + rangos; si la señal no aparece, se publica el resultado negativo.

## 6. Criterios de éxito del piloto

- 3/3 eventos con fuente citada (cita verbatim).
- ≥ 1–2 eventos con alerta ≥ 7 días antes de la mortalidad reportada.
- Carga de alertas mejor que el baseline de clorofila sola.
- Scoreboard con ≥ 4 boletines emitidos y archivados **antes** del desenlace.

## 7. Scoreboard (registro público e inmutable)

Cada lunes se emite el boletín (`boletines/YYYY-MM-DD.md`) y se archiva el archivo de predicción (`scoreboard/YYYY-MM-DD.parquet` + firma/hash) **antes** de conocer el desenlace. Al cerrar la temporada se compara contra reportes públicos de SERNAPESCA/IFOP. No se editan predicciones pasadas.

## 8. Disclaimer (en dashboard, boletín y repo)

> Este es un ejercicio independiente de análisis de datos abiertos. **No es una alerta oficial ni reemplaza** a IFOP, SERNAPESCA ni a los programas de monitoreo de la industria. Los datos satelitales tienen latencia y cobertura parcial; la ausencia de alerta **no implica ausencia de riesgo**. No se identifica a empresas ni centros como "en riesgo". No constituye asesoría de ningún tipo. Código abierto bajo licencia MIT; contenido bajo CC-BY-4.0.

## 9. Changelog

| Versión | Fecha | Cambio | Hash |
|---|---|---|---|
| 1.0 | (al cierre de S4) | Versión inicial publicada | (pendiente) |
