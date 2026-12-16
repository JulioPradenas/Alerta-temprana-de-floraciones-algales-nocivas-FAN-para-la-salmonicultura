# Catálogo de eventos FAN con citas verificables (S5 + ampliación histórica)

**Fecha:** 16-dic-2026 · **Estado:** catálogo ampliado a **10 eventos**; los 3 eventos originales tienen revisión humana confirmada (`revision_humana=true`), los **7 nuevos son borrador** (`revision_humana=false`). El corpus creció a **49 fragmentos de 16 fuentes**. El extractor LLM y su golden set siguen evaluados sobre el conjunto original de 20 fragmentos (E5.2/E5.3).

## Entregables

- Corpus: `reports/eventos/corpus.yaml` — **49 fragmentos** de **16 fuentes primarias** (SERNAPESCA, Mardones et al. 2021, León-Muñoz et al. 2018, Pinto-Torres et al. 2022), con URL, fecha de publicación y texto transcrito.
- Catálogo: `reports/eventos/event_catalog.yaml` — **10 eventos** con esquema Pydantic y cita por campo (3 revisados, 7 borrador).
- Etiquetas in-situ: `reports/eventos/insitu_labels.csv` — valores y citas de células/mL, clorofila-a y peces retirados; auditoría en `tests/test_insitu.py`.
- Golden set: `reports/eventos/golden_set.yaml` — **20 fragmentos con etiquetas manuales** (no consta revisión humana separada) para 5 campos.
- Extractor: `src/fan_risk/llm/` (Gemini 3.5 Flash Lite, JSON/Pydantic, citas obligatorias y reintentos) y `scripts/evaluate_llm.py`.
- Parquet generado: `data/processed/event_catalog.parquet` (no versionado).
- Validación: `scripts/build_event_catalog.py` exige al menos 20 fragmentos, una cita para cada campo con valor y que la cita aparezca en el texto del fragmento. Tests: `tests/test_event_catalog.py`.
- Evaluación LLM: **F1 = 1,00** en `taxon`, `fecha_inicio`, `fecha_fin`, `region` y `toneladas`; 0 fallos y 0 campos sin respaldo. Detalle y predicciones en `reports/llm_eval.md` y `reports/eventos/llm_eval_predictions.json`.

## Eventos del catálogo

| `event_id` | Taxón | Tipo | Fecha/período | ACS | Tonelaje (definición) | Centros nombrados en la fuente | Confianza |
|---|---|---|---|---|---|---|---:|
| `reloncavi_2016` | *Pseudochattonella verruculosa* | mortalidad | **verano austral 2016 (feb–mar)**; precisión mes | 2 | 40.000 t (biomasa afectada, `>40,000 tons of biomass lost`) | no individualizados | alta |
| `comau_2021` | *Heterosigma akashiwo* | mortalidad | inicio 2021-03-27; activación de planes hasta 2021-04-01 | 17A | 4.756 t (retiradas al 25-abr-2021, 99 %) | Loncochalgua, Leptepu, Porcelana, Cascada, Antepulli y Caleta Soledad | alta |
| `magallanes_2026` | *Leptocylindrus minimus* | mortalidad | 2026-10-08 → 2026-10-14 | 43A, 43B | 917,79 t (mortalidad estimada, peces muertos cosechados) | Taraba 7 (120172), Taraba 8 (120155) | alta |

Cada celda con valor tiene `citas[campo] = {fragment_id, cita}` en el YAML; el test verifica que la cita sea un subtexto del fragmento. Por ejemplo, `toneladas` de Comau cita la frase de SERNAPESCA del 26-abr-2021 con 4.756 t retiradas (99 %), y `taxon` cita “Heterosigma akashiwo” de la nota del 2-abr-2021.

## Ampliación histórica (borrador)

Se agregaron **7 eventos** con fuentes oficiales y citas; los 3 originales se conservan. Los nuevos no se usaron en el backtest S4 ni en la evaluación LLM.

| `event_id` | Taxón | Tipo | Fecha de reporte | ACS | Toneladas (definición) | Revisión |
|---|---|---|---|---|---|---|
| `chiloe_pilpilehue_2019` | *Pseudochattonella cf. verruculosa* | mortalidad | 2019-03-15 | 10B | 123 (mortalidad estimada) | borrador |
| `reloncavi_2019_prealerta` | — | declaración | 2019-10-24 | 2 | — | borrador |
| `quellon_tepun_2020` | *Cochlodinium sp* | mortalidad | 2020-04-06 | 12A | — | borrador |
| `aysen_2022` | *Pseudochattonella* spp. + *Rizhosolenia* | mortalidad | 2022-01-13 | 31A, 30A, 30B | 2.666 (biomasa afectada) | borrador |
| `reloncavi_2023` | *Thalassiosira pseudonana* | mortalidad | 2023-11-29 | 2 | 927 (mortalidad estimada) | borrador |
| `hornopiren_2024` | *Heterosigma akashiwo* | mortalidad | 2024-04-19 | 17B | 288,3 (mortalidad estimada) | borrador |
| `aysen_2024` | *Pseudochatonella* spp. | mortalidad | 2024-01-09 | 22B | 4.994,32 (mortalidad estimada) | borrador |

**Etiquetas in-situ/oficiales** en `reports/eventos/insitu_labels.csv`: 20.000 células/mL en Reloncaví 2016 (Mardones 2021); ~70.000 células/mL y 70 mg/L de clorofila-a en Comau 2021 (Pinto-Torres et al. 2022); >250 células/mL en Chiloé 2019 (SERNAPESCA); 861.067 peces retirados en Quellón 2020 (SERNAPESCA). Todas las citas se auditan contra el corpus en `tests/test_insitu.py`.

## Hallazgo que corrige S3/S4: fecha de Reloncaví 2016

Mardones et al. (2021) y León-Muñoz et al. (2018) sitúan el evento de Reloncaví 2016 en el **verano austral 2016 (febrero–marzo)**, no en abril:

- Mardones: “...US$ 800 M in austral summer 2016” (fragmento F24).
- León-Muñoz: “...during the 2016 austral summer (February-March) killed nearly 12% of the Chilean salmon production...” (F28).

La etiqueta histórica `reloncavi_2016` / “abril-2016” de C2/C4/S3 se conserva por trazabilidad, pero **no es la fecha del evento**. El backtest S4 se actualizó a una referencia `2016-03-01` (`config/asof_v0.yaml`) y se regeneraron los CSV: el resultado no cambia (sigue sin alerta en la ventana; máximo `z_chl` en casos en enero–marzo 1,99; primer `z≥2` en mayo–junio, posterior al evento). Ver `reports/backtest.md`.

## Límites y campos nulos

- **Alcance de la evaluación LLM:** se evaluó extracción por fragmento con 20 casos; no se evaluó extracción automática de eventos completos ni la generación del catálogo. El catálogo de 10 eventos es una curaduría manual con Pydantic y citas; la ampliación no se reevaluó con el LLM.
- **Revisión humana:** confirmada por el usuario el 16-dic-2026 solo para los 3 eventos originales (`revision_humana=true`). Los 7 eventos nuevos están en borrador (`revision_humana=false`) y requieren revisión antes de publicarse como definitivos. El golden set conserva etiquetas manuales del asistente y no consta revisado por una persona aparte.
- **Campos nulos a propósito:** los nuevos eventos tienen fechas de reporte pero no siempre fechas de inicio/fin, comuna, centros o tonelaje. Chiloé 2019 y Quellón 2020 incluyen comuna; el resto deja `comuna=null`. `umbral_referencia` no se asigna evento por evento. No se imputan datos faltantes.
- **Definiciones de tonelaje:** Reloncaví es biomasa perdida (>40.000 t, no tonelaje de mortalidad); Comau es mortalidad retirada al 25-abr (4.756 t); Magallanes es tonelaje de peces muertos cosechados (917,79 t). No son magnitudes estrictamente comparables.
- **ACS/región de Reloncaví:** la región y ACS 2 se apoyan en notas de SERNAPESCA posteriores (2019/2023) sobre el Seno de Reloncaví; el evento de 2016 no nombra los centros individualmente (C4 usa 3 réplicas espaciales).
- **Centros de Magallanes:** la fuente nombra Taraba 7 y 8; C4 incluye 7 centros de ACS 43A/43B como casos de la ACS, no necesariamente todos con mortalidad verificada. El 8-oct se informaron ~300 t preliminares; al 14-oct el total fue 917,79 t.
- **Fecha de Comau:** la nota del 2-abr-2021 dice que los planes se activaron “entre el 27 de marzo y el 1 de abril de 2021”; no fija el inicio del bloom ni una fecha de cierre. El `fecha_fin` queda nulo.
- **Cobertura espacial:** los eventos nuevos incluyen algunos fuera de los 21 centros C4 (Chiloé, Quellón y Aysén); se incorporan al catálogo histórico pero no se usaron en el backtest as-of. La región de Chiloé 2019 queda nula porque el texto de SERNAPESCA identifica Castro/Chiloé pero no la región de forma explícita.

## E5 cerrado y ampliación posterior

E5.1–E5.4 quedaron cubiertos con los 3 eventos originales. La ampliación a 10 eventos es un paso posterior: los 7 nuevos están en **borrador** y no tienen revisión humana confirmada.

## Siguiente

- Revisar los 7 eventos nuevos y decidir si se marcan `revision_humana=true`.
- Integrar los eventos que caen dentro de C4 al backtest as-of solo con una hipótesis pre-registrada; no reutilizar el análisis de 3 eventos.
- Mantener las etiquetas in-situ separadas del catálogo hasta su revisión.
