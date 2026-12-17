# Protocolo pre-registrado de evaluación histórica ampliada — índice v0 en 9 eventos de mortalidad

**Versión:** 1.0 · **Fecha de pre-registro:** 16-dic-2026 · **SHA-256:** ver `docs/protocolo_evaluacion_ampliada.sha256` · **Estado:** pre-registrado antes de calcular features de los sitios ampliados.

> Esta es una evaluación histórica retrospectiva y **no reabre el no-go de alerta temprana** de S4 (`reports/s4_decision.md`). El producto vigente sigue siendo el monitor semanal/nowcast (`docs/protocolo_monitoreo.md`). No se cambiará el índice, los umbrales ni la persistencia en función de este resultado. Si es negativo, se publica igual.

## 1. Pregunta

¿La regla primaria del índice v0 (`alerta`: `z_chl ≥ 2` durante dos semanas consecutivas) habría señalado los **seis eventos de mortalidad nuevos** en la ventana de **7–14 días antes de la fecha de referencia**? La evaluación amplía la evidencia de 3 a 9 eventos de mortalidad usando el mismo dato CHL 4 km MY, las mismas latencias as-of y la misma climatología con años previos. Los tres eventos originales se reportan por separado como antecedente; la prueba nueva son los seis eventos nuevos.

No se evalúa alerta temprana prospectiva ni se afirma que el índice sea una alerta oficial. Fechas, umbrales y reglas quedan congelados en este archivo; cualquier enmienda se numera y se fecha antes del análisis que la motive.

## 2. Eventos y fechas de referencia

Los nueve eventos de `tipo=mortalidad` del catálogo S5 revisado (`reports/eventos/event_catalog.yaml`). Cuando la fuente solo da fecha de reporte, se usa esa fecha como **fecha de referencia** (`date_exact=false`): una alerta en la ventana primaria queda medida respecto del reporte, no necesariamente del inicio biológico del evento. La fecha de referencia no se optimiza por resultado.

| `event_id` | Fecha de referencia | `date_exact` | Origen de la fecha | ACS afectada(s) |
|---|---:|---|---|---|
| `reloncavi_2016` | 2016-03-01 | false | verano austral 2016 (feb–mar); referencia aproximada | 2 |
| `chiloe_pilpilehue_2019` | 2019-03-14 | true | mortalidad notificada el 14-mar-2019 | 10B |
| `quellon_tepun_2020` | 2020-04-02 | true | mortalidad ocurrida el 2-abr-2020 | 12A |
| `comau_2021` | 2021-04-02 | true | noticia SERNAPESCA del 2-abr-2021 | 17A |
| `aysen_2022` | 2022-01-13 | false | fecha de reporte (no hay fecha de inicio en la fuente) | 31A, 30A, 30B |
| `reloncavi_2023` | 2023-11-29 | false | fecha de reporte | 2 |
| `hornopiren_2024` | 2024-04-19 | false | fecha de reporte | 17B |
| `aysen_2024` | 2024-01-09 | false | fecha de reporte | 22B |
| `magallanes_2026` | 2026-10-09 | true | noticia SERNAPESCA del 9-oct-2026 | 43A, 43B |

**Cohorte primaria:** los seis eventos nuevos de mortalidad (`chiloe_pilpilehue_2019`, `quellon_tepun_2020`, `aysen_2022`, `reloncavi_2023`, `hornopiren_2024`, `aysen_2024`).
**Cohorte secundaria, informativa:** los tres eventos originales (2016, 2021, 2026), con las mismas definiciones; no cuentan como evidencia nueva. El total de 9 se reporta como recuento conjunto.
**Excluido de la cohorte de mortalidad:** `reloncavi_2019_prealerta` (`tipo=declaracion`, sin mortalidades). Se describe aparte con los mismos sitios de ACS 2; no entra en el criterio primario.

## 3. Sitios y roles

- **Eventos originales (3):** los 21 sitios de `reports/spike/C4_sites.csv`, sin cambios (3 casos + 2 controles en 2016; 5 + 2 en Comau 2021; 7 + 2 en Magallanes 2026).
- **Eventos nuevos con ACS 10B, 12A, 17B, 22B, 31A/30A/30B (5):** todos los centros con centro/ACS/coordenada de las ACS afectadas como **casos** (115 casos) y cuatro centros de dos ACS de control por evento (20 controles), de `reports/spike/C4_sites_ampliado.csv`. Detalle y exclusiones (7 centros sin coordenada SUBPESCA) en `reports/spike/C4_ampliado.md`.
- **`reloncavi_2023`:** reutiliza los cinco sitios de ACS 2 del C4 original (3 casos y 2 controles, mismos códigos), pues la ACS ya estaba representada. No se duplican centros con `evento` distinto; el emparejamiento evento→sitios queda fijado en `config/asof_ampliado_v0.yaml`.
- **`reloncavi_2019_prealerta`:** usa los mismos cinco sitios de ACS 2 solo para descripción; no es un evento de desenlace.

Los casos del C4 ampliado son réplicas de la **ACS afectada**: no verifican mortalidad centro por centro, igual que el criterio de Magallanes en C4. Los controles son de conveniencia (ACS vecina no mencionada en la fuente): ausencia de reporte no es prueba negativa.

## 4. Datos, features y regla congelada

- **CHL 4 km MY diario** (producto `cmems_obs-oc_glo_bgc-plankton_my_l4-gapfree-multi-4km` ya usado en S4), historia 2011-01-01 → 2026-12-14. La historia 2011–2015 (`chl_4km_hist`) es la línea base de 2016; para los sitios nuevos se construye con el mismo pipeline de buffers de 4 km.
- **Emisiones semanales:** lunes desde 2016-01-04 hasta 2026-12-14 (`issue_weekday: 0`), ventana de features de 7 días; **cutoff CHL = `week_start - 8 días`** (latencia MY 8 d), igual que `config/asof_v0.yaml`.
- **Anomalía y climatología:** `y = log10(CHL + 0.1)`; línea base por día del año con ventana ±15 días, mediana y MAD, **solo años anteriores** (`only_prior_years=True`), sin imputación; `z_chl` es la mediana rodante de 7 días de las anomalías diarias. `coverage_frac ≥ 0.15`; si no hay dato se mantiene `sin_dato` (no es normal).
- **Regla primaria `alerta`:** `z_chl ≥ 2.0` en **dos emisiones consecutivas** (exactamente 7 días), con cobertura suficiente. Es la definición del índice v0 (`config/index_v0.yaml`), sin recalibrar.
- **Datos atmosféricos/físicos:** no se amplía ERA5/GLORYS a los sitios nuevos en esta evaluación. La regla primaria `alerta` del índice v0 es solo CHL y no depende de esos campos; los precursores y la comparación de `vigilancia`/índice completo quedan fuera de alcance. El baseline CHL sí se reporta (`z_chl ≥ 1` y `z_chl ≥ 2` sin persistencia).
- **Fechas de emisión evaluables:** emisiones con `week_start` tal que `fecha_referencia - 14 d ≤ week_start ≤ fecha_referencia - 7 d` (ventana primaria; misma definición que S4). Cuando la fecha coincide con lunes, se incluyen ambos extremos.

## 5. Métricas primarias y criterio de decisión

1. **Alerta por evento.** Para cada evento, `alerta_en_ventana = sí` si **al menos un sitio de caso** de su ACS tiene `risk_level == "alerta"` en una emisión de la ventana primaria. El evento es **evaluable** si al menos un caso tiene `z_chl` válido (y cobertura ≥ 0,15) en alguna emisión de la ventana; si no, queda `no evaluable` y no se recodifica como “no alerta”.
2. **Recall de la cohorte primaria:** eventos con alerta / eventos evaluables (6 eventos nuevos). Además se reportan los 3 originales por separado y el total sobre 9.
3. **Criterio pre-registrado de replicación:** al menos **2 de 6** eventos nuevos evaluables con alerta en la ventana primaria. Menos de 2 se informa como **resultado negativo** para esta prueba. No hay prueba de significación ni ajuste por múltiples comparaciones con n = 9; el resultado es descriptivo, con numeradores y denominadores explícitos.
4. **Lead time:** días entre la primera emisión con alerta de un caso y la fecha de referencia (se informa aunque sea fuera de la ventana). Para fechas `date_exact=false` se etiqueta como “días antes del reporte”, no como anticipación al inicio del evento.
5. **Carga de alertas fuera de eventos:** sitio-semanas evaluables del **2-ene-2017 → 29-dic-2025** (mismo `load_period` de S4), excluyendo ±14 días alrededor de cualquiera de los 9 eventos para los sitios de su evento; alerta = `risk_level == "alerta"`. Se reportan numerador, denominador y tasa, por separado para C4 original y C4 ampliado. También se reporta una tasa agregada a nivel **ACS-semana** (cualquier sitio en alerta) como lectura espacial auxiliar.

## 6. Análisis secundarios y sensibilidad (no cambian el criterio primario)

- Conteos de sitios evaluables y alertados por evento; `z_chl` máximo y mediana de casos en la ventana.
- Señal CHL sin persistencia (`z_chl ≥ 2` en la ventana) y señal moderada CHL (`z_chl ≥ 1`), con sus denominadores.
- Rejilla de sensibilidad fijada en `config/asof_ampliado_v0.yaml`: `z_thresholds = [1.5, 2.0, 2.5, 3.0]` × `persistences = [1, 2, 3]`, con la misma ventana primaria. Se publica completa, no se elige un resultado favorable.
- Para los eventos con `date_exact=false`, reporte descriptivo de alertas en los 30 días previos a la fecha de reporte. No se reemplaza la fecha primaria ni se recalcula el criterio.
- `reloncavi_2019_prealerta`: descripción de la señal en la ventana alrededor de su fecha de reporte (2019-10-24) con los cinco sitios de ACS 2; fuera de todos los denominadores primarios.
- `reloncavi_2023` se reporta en la cohorte primaria (es uno de los seis eventos nuevos), usando los sitios C4 originales de ACS 2.

## 7. Límites declarados de antemano

- **No es validación prospectiva:** los eventos son históricos y el catálogo se revisó antes de este pre-registro; no hay predicciones archivadas antes del desenlace.
- **Solo 2 eventos nuevos tienen fecha de inicio explícita.** En los otros cuatro la referencia es la fecha de reporte, por lo que “lead” respecto del inicio real es incierto y probablemente menor. Un resultado positivo no probaría alerta temprana.
- **Los sitios nuevos tienen muchos casos por ACS** (14–41) y sólo 4 controles por evento; la comparación de tasas por sitio-week pondera por número de centros. Por eso se informa también ACS-semana y los denominadores.
- El C4 ampliado no verifica mortalidad individual por centro; los controles no verifican ausencia de reportes fuera del catálogo.
- La climatología y las features se calculan con el mismo código del backtest, pero el set de sitios es nuevo; puede haber cobertura distinta en sitios nuevos. Se reporta cobertura y `no evaluable`, sin imputar.
- Los datos de CHL pueden haber cambiado si se redescarga un producto reprocesado; se usa la copia ya descargada para S4 y se registran fechas/versiones de los archivos en los resultados.

## 8. Congelamiento, enmiendas y salidas

- Hash SHA-256 de este documento antes de calcular resultados: `docs/protocolo_evaluacion_ampliada.sha256`; el hash se registra en el commit y en `reports/evaluacion_ampliada/registro.json`.
- **Enmiendas:** solo antes de mirar el resultado que las motive; se agrega una fila versionada con fecha y motivo. No se cambian umbrales, persistencia, fechas ni sitios después de ver resultados.
- **Salidas previstas:** `reports/evaluacion_ampliada/resultados.md`; tablas `eventos.csv`, `reglas.csv`, `sensibilidad.csv`; `manifiesto.json` con hash, versiones y rutas. La evaluación cuantitativa se ejecutará después de congelar este protocolo; ningún resultado de los sitios nuevos se usó para escribir estas reglas.
