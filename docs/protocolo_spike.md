# Protocolo del spike (S0) — go/no-go

**Versión:** 1.0 · **Fecha:** 15-dic-2026 · **Time-box:** 3 días
**Dueño:** Julio · **Salida:** `reports/memo_go_no_go.md` + entrada `GO / GO con restricciones / PIVOTE`

## Propósito

Decidir con criterios numéricos, antes de comprometer 7 semanas, si los datos abiertos alcanzan para construir el MVP. Ya está verificado: acceso anónimo a los zarr de Copernicus, existencia del 300 m mensual, señal en Comau 2021, umbrales y centros de SERNAPESCA (§3 del PLAN). **El spike no repite eso: cierra los cuatro huecos que quedan.**

## Chequeos

| # | Chequeo | Umbral GO | Cómo se mide | Evidencia a guardar |
|---|---|---|---|---|
| **C1** | Crosswalk de centros | **≥ 95 %** de los 1.354 centros con ACS; las 83 ACS presentes | Join de las **tres** listas de centros de la planilla FAN (`Centros de cultivo` + los dos bloques de `Hoja3`); listar el 5 % restante y su causa | `reports/spike/C1_crosswalk.parquet` + `C1_faltantes.csv` + `C1.md` |
| **C2** | Cobertura 300 m en los 3 eventos | **≥ 15 %** de píxeles válidos en el buffer del sitio ancla: Reloncaví abr-2016, Comau abr-2021, Magallanes oct-2026 | Recorte del zarr MY 300 m mensual + `flags`; `coverage_frac` por sitio | `reports/spike/C2_coverage.csv` + 3 mapas |
| **C3** | NRT accesible y latencia | Descarga OK y **latencia observada ≤ 3 días** | Último chunk del NRT 4 km vs `end_datetime` del STAC | `reports/spike/C3_latency.md` con timestamp |
| **C4** | Universo de casos | **≥ 3 sitios de caso + 2 controles por evento**, con centro/ACS y fuente | Catálogo mínimo a mano desde SERNAPESCA/IFOP | `reports/spike/C4_sites.csv` |

## Regla de decisión

- Falla **C1 o C4** ⇒ no hay unidad de análisis o no hay casos: **PIVOTE obligatorio antes de S1** (reformular a nivel de ACS, o cambiar de región/fuente). No continuar por inercia.
- Falla **C2 en un solo evento** ⇒ ese evento pasa a "control/solo mensual"; se sigue con los otros, documentándolo.
- Falla **C3** ⇒ el modo sombra arranca con MY y latencia de ~8 días, con la restricción escrita en el protocolo.
- Pasan los cuatro ⇒ **GO**.

## Memo de salida (1 página)

1. Resultado C1–C4 (tabla con medido vs umbral).
2. Decisión: GO / GO con restricciones / PIVOTE.
3. Restricciones y riesgos aceptados.
4. Qué cambia en S1 respecto al plan (si algo).

## Checklist operativo (en orden)

- [x] Descargar la planilla FAN vigente y versionarla en `data/raw/sernapesca/` con fecha.
- [x] Hacer el join centros↔ACS y contar cobertura → **C1: GO con restricciones** (`reports/spike/C1.md`).
  - 1.354 / 1.354 centros con ACS asignable (100 %), 84 áreas en vez de 83.
  - Restricción principal: ninguna hoja por sí sola cubre el universo; usar `acs_final` del crosswalk.
  - `43` desdoblada en `43A`/`43B`; `62` (3 centros) sin área en `Hoja3` y sin región.
- [x] Recortar el 300 m de cada sitio ancla y calcular `coverage_frac` → **C2: GO con restricciones** (`reports/spike/C2.md`).
  - Versión fijada `202211`: Reloncaví abr-2016 17,39 %, Comau abr-2021 19,17 %, Magallanes oct-2026 30,37 % (umbral 15 %).
  - Restricción principal: la reprocesión `202611` anula abr/jul-2016 a nivel global (0 válidos); no seguir «la última» sin re-verificar.
  - Magallanes es un proxy de fiordo (área 43A/43B), no un buffer de centro: C4 debe fijar coordenadas reales.
- [x] Descargar el último chunk NRT 4 km y medir latencia real → **C3: GO** (`reports/spike/C3_latency.md`).
  - NRT diario 4 km: latencia observada 1,96 días (≤ 3), con timestamp de medición; STAC `end_datetime` y último dato real (Comau) coinciden.
  - MY diario de referencia: 8,96 días — fuera del umbral, queda descartado por evidencia.
  - Dataset diario correcto: `gapfree-multi-4km_P1D` (el `multi-4km_P1M` del mismo producto es mensual).
- [ ] Armar la lista de 3 sitios de caso + 2 controles por evento con fuente.
- [ ] Escribir el memo y crear el tag `spike-go` o `spike-pivot` en el repo.
