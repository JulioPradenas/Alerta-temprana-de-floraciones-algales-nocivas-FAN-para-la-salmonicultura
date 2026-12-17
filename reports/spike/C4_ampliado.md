# C4 ampliado — casos y controles para las ACS de los eventos nuevos

**Fecha:** 16-dic-2026 · **Criterio:** `docs/protocolo_spike.md` (mínimo ≥3 sitios de caso y ≥2 controles por evento, con centro, ACS, coordenadas y fuente) · **Evidencia:** `reports/spike/C4_sites_ampliado.csv` · **Pre-registro:** `docs/protocolo_evaluacion_ampliada.md`.

## Resultado

| Evento | ACS afectada(s) | Casos | ACS de control | Controles | Total |
|---|---|---|---:|---:|---:|
| `chiloe_pilpilehue_2019` | 10B | 14 | 10A, 9A | 4 | 18 |
| `quellon_tepun_2020` | 12A | 23 | 12B, 11 | 4 | 27 |
| `aysen_2022` | 31A, 30A, 30B | 41 | 28A, 31B | 4 | 45 |
| `hornopiren_2024` | 17B | 29 | 1, 8 | 4 | 33 |
| `aysen_2024` | 22B | 8 | 21C, 22A | 4 | 12 |

**Total:** 135 filas (115 casos, 20 controles) para 5 eventos y 7 ACS. El C4 original (`C4_sites.csv`, 21 filas de 3 eventos) se conserva sin cambios.

`reloncavi_2023` usa la ACS 2, que ya estaba representada en el C4 original: se reutilizan los 5 sitios de dicha ACS (3 casos y 2 controles) y no se duplican filas. `reloncavi_2019_prealerta` es una declaración sin mortalidad, no un evento de desenlace; queda fuera de la evaluación primaria y comparte solo la ACS 2.

## Selección de casos

**Casos = todos los centros con centro, ACS y coordenada de SUBPESCA que pertenecen a la(s) ACS afectada(s) por la nota del evento.** No se filtra por CHL ni por resultado. Es el mismo criterio de "caso a nivel de ACS" que el C4 original usó en Magallanes: no todos los casos tienen mortalidad individual verificada; son réplicas espaciales de la ACS cuyo evento la fuente circunscribe.

La intersección entre el universo C1 (1.354 centros de la planilla FAN) y la capa SUBPESCA tiene 115 de los 122 centros de estas ACS. Quedan fuera 7 por no tener fila con coordenada en SUBPESCA:

- 12A: `102837`.
- 17B: `100088`, `100096`, `101551`.
- 30A: `110487`.
- 30B: `110316`, `110319`.

No se inventan coordenadas. `Pilpilehue` (Chiloé 2019) no se puede mapear a un código con la capa consultada; por eso los 14 centros de la ACS 10B se incluyen como casos de ACS. En Quellón el centro nombrado `Tepun (102043)` coincide con el código `102043` de SUBPESCA y está entre los casos de 12A.

## Selección de controles

Para cada evento se eligen **dos ACS de control** con este orden determinista:

1. misma región que la ACS afectada, con ≥3 centros con coordenada;
2. sin evento FAN en el catálogo 2011–2026 y sin uso previo como caso o control en el C4 original;
3. menor distancia entre su centroide (media de centros) y el centroide de cualquiera de las ACS afectadas, con desempate por código de ACS;
4. se excluyen 22C y 23C por estar mencionadas en las fuentes de Aysén con planes FAN (2024) o mortalidad por hipoxia (2022).

De cada ACS de control se toman los **dos centros más cercanos** al conjunto de ACS afectadas. Es un control de conveniencia, como el C4 original: ausencia de reporte no es prueba negativa y no se verificó aquí la operación de cada centro en la fecha del evento.

| Evento | ACS control | Centros de control |
|---|---|---|
| `chiloe_pilpilehue_2019` | 10A, 9A | 10A `100104`, `101003`; 9A `102115`, `102146` |
| `quellon_tepun_2020` | 12B, 11 | 12B `101045`, `102512`; 11 `103376`, `103639` |
| `aysen_2022` | 28A, 31B | 28A `110134`, `110619`; 31B `110206`, `110916` |
| `hornopiren_2024` | 1, 8 | 1 `101262`, `101680`; 8 `103333`, `103566` |
| `aysen_2024` | 21C, 22A | 21C `110819`, `110830`; 22A `110682`, `110917` |

## Fuentes y regeneración

- Centro y ACS: planilla FAN de SERNAPESCA (`planilla_FAN_20261214.xlsx`) y crosswalk C1 (`reports/spike/C1_crosswalk.parquet`); la columna usada es `acs_final`.
- Coordenadas, topónimo, comuna y titular actual: MapServer de SUBPESCA, *Concesiones de Acuicultura de Salmones* (`IDE_PUBLICO`), consultado el 2026-12-16. Son centroides de polígono de concesión, no puntos de navegación. El titular es el actual, no necesariamente el de la fecha del evento.
- Fuente del evento: la URL de cada ficha de `reports/eventos/event_catalog.yaml` (SERNAPESCA).
- Regenerable: `PYTHONPATH=src .venv/bin/python scripts/c4_sites_ampliado.py` (requiere red; consulta SUBPESCA). Valida el mínimo con `validar_catalogo(..., eventos=EVENTOS_C4_AMPLIADO)`.
- Tests: `tests/test_c4_ampliado.py` (conteos, ACS de casos/controles, unicidad y fuentes; no usa red).

## Límites

- La unidad es la ACS: los casos son todos los centros con coordenada de la ACS afectada, no centros con mortalidad individual confirmada. En Aysén 2022 la nota informa 5 centros afectados sin nombrarlos; en Hornopirén 2024 y Aysén 2024 tampoco se nombran; en Chiloé 2019 se nombra Pilpilehue pero no se encuentra código en SUBPESCA.
- Los controles son de conveniencia y no cubren todos los centros de las ACS de control: dos centros por ACS. No se verificó ausencia de otros eventos FAN en la ventana; se asume "sin reporte en el catálogo" como en el C4 original.
- `reloncavi_2023` reutiliza sitios del C4 original (ACS 2) por estar ya representada; no es una muestra independiente de 2016.


## Evaluación posterior

El pre-registro se ejecutó después de congelarlo: **0/6 eventos nuevos con alerta en la ventana primaria (0/9 con los originales)**; no cumple el criterio ≥2/6. Ver `reports/evaluacion_ampliada/resultados.md`. Esta ampliación no cambia el no-go de S4.
