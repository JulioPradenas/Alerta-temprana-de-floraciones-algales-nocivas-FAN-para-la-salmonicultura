# Catálogo de eventos FAN con citas verificables (S5, E5.1–E5.4 parcial)

**Fecha:** 16-dic-2026 · **Estado:** borrador curado y auditado; **revisión humana pendiente** (`revision_humana=false`) y **extracción LLM/golden set pendiente** porque `GEMINI_API_KEY` está vacía. No se presenta como catálogo publicado.

## Entregables

- Corpus: `reports/eventos/corpus.yaml` — **33 fragmentos** de **10 fuentes primarias** (SERNAPESCA, Mardones et al. 2021, León-Muñoz et al. 2018), con URL, fecha de publicación y texto transcrito.
- Catálogo: `reports/eventos/event_catalog.yaml` — **3 eventos** con esquema Pydantic y cita por campo.
- Parquet generado: `data/processed/event_catalog.parquet` (no versionado).
- Validación: `scripts/build_event_catalog.py` exige al menos 20 fragmentos, una cita para cada campo con valor y que la cita aparezca en el texto del fragmento. Tests: `tests/test_event_catalog.py`.
- Evaluación LLM: ver `reports/llm_eval.md` (no ejecutada).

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

- **Sin extracción LLM/golden set:** no hay clave de Gemini; no se midió F1 por campo. El catálogo es una curaduría manual con Pydantic, no una evaluación de un extractor LLM.
- **Sin revisión humana:** todas las filas llevan `revision_humana=false`. El catálogo no debe publicarse como definitivo hasta esa revisión.
- **Campos nulos a propósito:** `comuna` no la informa la noticia para los 3 eventos; `fecha_fin` de Comau no está documentada en las notas; `celulas_max` de Comau/Magallanes no se encontró en las fuentes del corpus; `umbral_referencia` no se asigna evento por evento.
- **Definiciones de tonelaje:** Reloncaví es biomasa perdida (>40.000 t, no tonelaje de mortalidad); Comau es mortalidad retirada al 25-abr (4.756 t); Magallanes es tonelaje de peces muertos cosechados (917,79 t). No son magnitudes estrictamente comparables.
- **ACS/región de Reloncaví:** la región y ACS 2 se apoyan en notas de SERNAPESCA posteriores (2019/2023) sobre el Seno de Reloncaví; el evento de 2016 no nombra los centros individualmente (C4 usa 3 réplicas espaciales).
- **Centros de Magallanes:** la fuente nombra Taraba 7 y 8; C4 incluye 7 centros de ACS 43A/43B como casos de la ACS, no necesariamente todos con mortalidad verificada. El 8-oct se informaron ~300 t preliminares; al 14-oct el total fue 917,79 t.
- **Fecha de Comau:** la nota del 2-abr-2021 dice que los planes se activaron “entre el 27 de marzo y el 1 de abril de 2021”; no fija el inicio del bloom ni una fecha de cierre. El `fecha_fin` queda nulo.

## Siguiente para completar E5

1. Configurar `GEMINI_API_KEY` (o decidir un extractor local) y construir el golden set de 20–30 fragmentos etiquetados a mano.
2. Implementar el extractor con prompt/schema Pydantic y reintentos; medir F1 por campo (fechas, números, región) con umbral ≥ 0,90 y cero campos sin respaldo.
3. Revisión humana completa del catálogo y marcar `revision_humana=true`; recién entonces publicar `event_catalog.parquet` como definitivo.
4. Si se quiere, corregir la etiqueta “abril-2016” en C2/C4/S3 o dejarla como etiqueta histórica con nota.
