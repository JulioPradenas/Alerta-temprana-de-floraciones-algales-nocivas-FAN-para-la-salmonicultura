# Catálogo de eventos FAN con citas verificables (S5, E5.1–E5.4)

**Fecha:** 16-dic-2026 · **Estado:** catálogo curado y auditado; **revisión humana confirmada** por el usuario el 16-dic-2026 (`revision_humana=true` en las 3 filas). El extractor LLM y su golden set ya fueron ejecutados (E5.2/E5.3); el catálogo de eventos es una curaduría manual trazable.

## Entregables

- Corpus: `reports/eventos/corpus.yaml` — **33 fragmentos** de **10 fuentes primarias** (SERNAPESCA, Mardones et al. 2021, León-Muñoz et al. 2018), con URL, fecha de publicación y texto transcrito.
- Catálogo: `reports/eventos/event_catalog.yaml` — **3 eventos** con esquema Pydantic y cita por campo.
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

## Hallazgo que corrige S3/S4: fecha de Reloncaví 2016

Mardones et al. (2021) y León-Muñoz et al. (2018) sitúan el evento de Reloncaví 2016 en el **verano austral 2016 (febrero–marzo)**, no en abril:

- Mardones: “...US$ 800 M in austral summer 2016” (fragmento F24).
- León-Muñoz: “...during the 2016 austral summer (February-March) killed nearly 12% of the Chilean salmon production...” (F28).

La etiqueta histórica `reloncavi_2016` / “abril-2016” de C2/C4/S3 se conserva por trazabilidad, pero **no es la fecha del evento**. El backtest S4 se actualizó a una referencia `2016-03-01` (`config/asof_v0.yaml`) y se regeneraron los CSV: el resultado no cambia (sigue sin alerta en la ventana; máximo `z_chl` en casos en enero–marzo 1,99; primer `z≥2` en mayo–junio, posterior al evento). Ver `reports/backtest.md`.

## Límites y campos nulos

- **Alcance de la evaluación LLM:** se evaluó extracción por fragmento con 20 casos; no se evaluó extracción automática de eventos completos ni la generación del catálogo. El catálogo de 3 eventos es una curaduría manual con Pydantic y citas.
- **Revisión humana:** confirmada por el usuario el 16-dic-2026; los 3 registros tienen `revision_humana=true`. El golden set conserva etiquetas manuales del asistente y no consta revisado por una persona aparte.
- **Campos nulos a propósito:** `comuna` no la informa la noticia para los 3 eventos; `fecha_fin` de Comau no está documentada en las notas; `celulas_max` de Comau/Magallanes no se encontró en las fuentes del corpus; `umbral_referencia` no se asigna evento por evento.
- **Definiciones de tonelaje:** Reloncaví es biomasa perdida (>40.000 t, no tonelaje de mortalidad); Comau es mortalidad retirada al 25-abr (4.756 t); Magallanes es tonelaje de peces muertos cosechados (917,79 t). No son magnitudes estrictamente comparables.
- **ACS/región de Reloncaví:** la región y ACS 2 se apoyan en notas de SERNAPESCA posteriores (2019/2023) sobre el Seno de Reloncaví; el evento de 2016 no nombra los centros individualmente (C4 usa 3 réplicas espaciales).
- **Centros de Magallanes:** la fuente nombra Taraba 7 y 8; C4 incluye 7 centros de ACS 43A/43B como casos de la ACS, no necesariamente todos con mortalidad verificada. El 8-oct se informaron ~300 t preliminares; al 14-oct el total fue 917,79 t.
- **Fecha de Comau:** la nota del 2-abr-2021 dice que los planes se activaron “entre el 27 de marzo y el 1 de abril de 2021”; no fija el inicio del bloom ni una fecha de cierre. El `fecha_fin` queda nulo.

## E5 cerrado

E5.1–E5.4 quedaron cubiertos: corpus, extractor LLM validado, golden set/evaluación y `event_catalog.parquet` con revisión humana (`revision_humana=true`).

## Siguiente

- **S6:** automatizar la actualización semanal del monitor y del boletín, y cerrar el dashboard v1.
- Opcional: usar el extractor LLM validado para regenerar candidatos de eventos completos y compararlos con la curaduría manual.
- Opcional: corregir la etiqueta “abril-2016” en C2/C4/S3 o dejarla como etiqueta histórica con nota.
