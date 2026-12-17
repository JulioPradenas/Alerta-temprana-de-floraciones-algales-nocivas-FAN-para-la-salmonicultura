# Revisión documental de las 7 fichas nuevas (16-dic-2026)

**Alcance:** siete eventos incorporados en la ampliación del catálogo S5: `chiloe_pilpilehue_2019`, `reloncavi_2019_prealerta`, `quellon_tepun_2020`, `aysen_2022`, `reloncavi_2023`, `hornopiren_2024` y `aysen_2024`.
**Resultado:** las 7 fichas quedan revisadas y aprobadas; `revision_humana=true` en los 10 registros del catálogo. La revisión no cambia el corpus ni la evaluación LLM previa (20 fragmentos de los 3 eventos originales).

## Método

El 16-dic-2026 se descargaron y cotejaron las notas oficiales de SERNAPESCA enlazadas en `fuente_url`: Chiloé 2019, Quellón 2020, Aysén 2022, Reloncaví 2023, Hornopirén 2024, Aysén 2024 y la prealerta de Reloncaví 2019. Para cada ficha se verificó: fecha de la nota, fecha del evento cuando el texto la hace explícita, ACS, taxón, toneladas y su definición, y que la cita textual aparezca en el fragmento del corpus. Se consistió toda ficha no nula con una cita en `citas` y se ejecutó `scripts/build_event_catalog.py`.

## Resultado por ficha

| `event_id` | Comprobación | Decisión |
|---|---|---|
| `chiloe_pilpilehue_2019` | Nota del 15-mar-2019: mortalidad del 14-mar, 123 t, centro Pilpilehue, ACS 10B, Castro, >250 células/mL de *Pseudochattonella cf. verruculosa*. | Aprobada. Se conserva `region=null` porque la nota no nombra la región. |
| `reloncavi_2019_prealerta` | Nota del 24-oct-2019: prealerta acuícola por detección de microalgas en ACS 2; **sin mortalidades**. | Aprobada como `tipo=declaracion`; no es evento de mortalidad y queda fuera del análisis primario. |
| `quellon_tepun_2020` | Nota del 6-abr-2020: centro Tepun (102043), ACS 12A, Quellón, Los Lagos; mortalidad del 2-abr; *Cochlodinium sp*; 861.067 peces retirados y 92 % de la población. | Aprobada. El tonelaje queda nulo; el conteo de peces vive en `insitu_labels.csv`. |
| `aysen_2022` | Nota del 13-ene-2022: cinco centros en ACS 31A-30A y 30B con mortalidades masivas; tres taxones; biomasa afectada de 2.666 t y 2.177 t retiradas. | Aprobada. `toneladas=2666` con definición `biomasa_afectada`. Se excluye el centro de ACS 22C por mortalidad asociada a bajas de oxígeno, no a FAN. |
| `reloncavi_2023` | Nota del 29-nov-2023: ACS 2, 927 t de mortalidad (1,9 % de 49.727 t), 11 centros en planes; *Thalassiosira pseudonana*. | Aprobada. No hay fecha de inicio documentada; se usa la fecha de reporte. |
| `hornopiren_2024` | Nota del 19-abr-2024: ACS 17B, Los Lagos; *Heterosigma akashiwo*; 6 centros con plan, 2 con plan de mortalidad; 288,3 t informadas. | Aprobada. La nota no individualiza los centros ni da fecha de inicio. |
| `aysen_2024` | Nota del 9-ene-2024: ACS 22B, Isla Victoria; 5 centros con planes y 3 con mortalidad; 4.994,32 t; *Pseudochattonella spp.* | Aprobada. Se excluyen 22C y 23C (solo planes, sin mortalidad). |

## Correcciones de la revisión

1. En `aysen_2022` se normalizó el campo `taxon` a la grafía aceptada: `Pseudochattonella verruculosa; Pseudochattonella spp.; Rhizosolenia aff. setigera`. La cita textual conserva la grafía de la fuente (`Rizhosolenia`). El corpus no se edita.
2. En `aysen_2024` se normalizó `Pseudochatonella spp` a `Pseudochattonella spp.`; la cita textual conserva `Pseudochatonella spp` tal como aparece en la nota.
3. No se modificaron fechas, ACS, toneladas ni definiciones. No se rellenos campos nulos: cuatro eventos solo tienen fecha de reporte y no fecha de inicio documentada.

## Límites aceptados

- Las fuentes de Aysén 2022, Reloncaví 2023, Hornopirén 2024 y Aysén 2024 no fijan la fecha de inicio del evento. En el análisis ampliado se usará `fecha_reporte` como fecha de referencia y `date_exact=false`; los resultados se informan como alertas relativas a la fecha de reporte, no como alerta temprana validada.
- Las cifras de toneladas no son estrictamente comparables entre eventos: `retiradas`, `mortalidad_estimada` y `biomasa_afectada` son definiciones distintas.
- La revisión es documental y de citas; no reemplaza una auditoría externa de cada laboratorio ni de las muestras.
- Las etiquetas in-situ de `insitu_labels.csv` mantienen `revision_humana=false`; sus citas se auditan con `tests/test_insitu.py`. No forma parte de la aprobación de las fichas de evento.

## Evidencia

- `reports/eventos/event_catalog.yaml` — 10 registros, todos `revision_humana=true`.
- `reports/eventos/corpus.yaml` — 49 fragmentos de 16 fuentes.
- `tests/test_event_catalog.py` — identificadores, citas y estado de revisión.
- `reports/event_catalog.md` — catálogo y tabla ampliada.
