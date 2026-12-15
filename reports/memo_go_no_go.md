# Memo go/no-go — Spike S0

**Fecha:** 14-dic-2026 · **Dueño:** Julio · **Protocolo:** `docs/protocolo_spike.md` · **Decisión:** **GO con restricciones** (tag `spike-go`)

## Resultado C1–C4

| Criterio | Umbral | Medido | Estado |
|---|---|---|---|
| **C1** Crosswalk centros ↔ ACS | ≥ 95 % de 1.354 centros; las 83 ACS | **1.354 / 1.354 = 100 %**; 84 ACS | ✅ GO con restricciones |
| **C2** Cobertura 300 m en 3 eventos | ≥ 15 % de píxeles válidos | Reloncaví **17,39 %**; Comau **19,17 %**; Magallanes **21,68 %** (versión `202211`) | ✅ GO con restricción de versión |
| **C3** NRT accesible y latencia | Descarga OK y latencia observada ≤ 3 días | NRT diario 4 km: **1,96 días**; MY diario: 8,96 días | ✅ GO |
| **C4** Universo de casos | ≥ 3 casos + 2 controles por evento, con centro/ACS y fuente | Reloncaví **3+2**; Comau **5+2**; Magallanes **7+2** | ✅ GO con restricciones |

**Decisión: GO con restricciones.** Los cuatro criterios se cumplen; no hay motivo para PIVOTE. Las restricciones son de versión de dato, de definición de controles y de disponibilidad histórica, no de viabilidad del MVP.

## Restricciones y riesgos aceptados

1. **Versión del 300 m fijada a `202211`.** La reprocesión `202611` anula abril y julio de 2016 a nivel global (0 % de válidos), justo el mes de Reloncaví. Cada versión nueva se re-verifica contra esos meses antes de adoptarla (`reports/spike/C2.md`).
2. **Magallanes se corrigió a Seno Taraba.** Las coordenadas reales de los centros 43A/43B (SUBPESCA) están en Seno Taraba, no en Seno Skyring; el recuadro proxy inicial quedó descartado. La cobertura corregida es 439/2.025 = 21,68 % y sigue sobre el umbral.
3. **`coverage_frac` incluye tierra en el denominador.** Es conservadora en recuadros costeros; se reporta junto a `land_frac` y `coverage_water_frac`. El recuadro de Comau sigue siendo el publicado en PLAN §3.1, más ancho que los centros del evento.
4. **Los controles C4 son de conveniencia.** Se definen como centros de una ACS vecina que la fuente del evento no menciona; es ausencia de reporte, no prueba negativa. Deben re-verificarse contra los reportes diarios de SERNAPESCA antes de usarse como etiqueta negativa.
5. **C4 tiene dos huecos conocidos.** `Loncochalgua` (Comau, ACS 17A) no se mapea a código en SUBPESCA, así que quedan 5 casos con coordenadas; Reloncaví se trabaja a nivel de ACS 2 con 3 centros como réplicas, porque la fuente científica no individualiza los centros afectados en 2016.
6. **El NRT no cubre 2016 ni 2021.** El NRT diario 4 km parte en 2023-10; el backtest histórico usa MY (300 m mensual y 4 km diario, con su latencia ~8 días modelada en el as-of). El NRT es el feed del modo sombra, no la fuente del backtest.
7. **La capa de 4 km no ve el fiordo.** El contraste 4 km vs 300 m en Comau (1,70 vs 69,84 mg/m³) obliga a la arquitectura híbrida de ADR-01: 300 m mensual para fiordo y 4 km diario para contexto/operación.
8. **Brecha de etiquetado entre fuentes.** 80 centros difieren de ACS entre la planilla SERNAPESCA y SUBPESCA; para C4 se usan centros con ACS coincidente y la unidad de análisis sigue siendo `acs_final` del crosswalk C1.

## Qué cambia en S1 respecto al plan

- Backtest histórico con MY 300 m **versión `202211`**; modo sombra con NRT diario 4 km (`...gapfree-multi-4km_P1D`), latencia ~2 días.
- El catálogo `reports/spike/C4_sites.csv` es el universo inicial de casos y controles; antes de etiquetar hay que re-verificar controles contra reportes diarios y resolver `Loncochalgua` si se quiere el sexto caso de Comau.
- Se agregan chequeos de pipeline para la reprocesión de cobertura (C2) y la latencia observada (C3), no solo para el metadato STAC.
- Los recuadros de C2 se alinean con los centros de C4; Comau conserva el recuadro publicado y Magallanes usa Seno Taraba.

## Evidencias

- C1: `reports/spike/C1.md`, `C1_crosswalk.parquet`, `C1_faltantes.csv`.
- C2: `reports/spike/C2.md`, `C2_coverage.csv`, 3 mapas.
- C3: `reports/spike/C3_latency.md`, `C3_latency.csv`.
- C4: `reports/spike/C4.md`, `C4_sites.csv`.
- Protocolo: `docs/protocolo_spike.md`; fuentes: `docs/fuentes.md`.
