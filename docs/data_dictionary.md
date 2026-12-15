# Diccionario de datos

Se actualiza en S1–S2 a medida que se crean las tablas. Las definiciones estables salen de las fuentes verificadas (`docs/fuentes.md`) y cada tabla implementada tiene su script de generación y su test.

## Estado de las tablas

| Tabla | Estado | Dónde vive |
|---|---|---|
| `dim_centro` | Implementada (S1, E1.1) | `data/processed/dim_centro.parquet`; `scripts/build_dimensions.py` |
| `dim_acs` | Implementada (S1, E1.1) | `data/processed/dim_acs.parquet`; `scripts/build_dimensions.py` |
| `dim_sitio_c4` | Implementada (S1, E1.4/C4) | `reports/spike/C4_sites.csv` |
| `fact_evento` | Definida; se implementa en S5 | — |
| `fact_ambient_site_week` | Definida; se implementa en S3 | — |

## `dim_centro` — centros de cultivo

Fuente: cruce de las tres listas de la planilla FAN de SERNAPESCA (ver `reports/spike/C1.md`).
El universo son los 1.354 centros de la hoja `Centros de cultivo`; la ACS sale del voto entre esa hoja y
los dos bloques de `Hoja3`.

| Columna | Tipo | Descripción |
|---|---|---|
| `codigo_centro` | string | Código del centro según SERNAPESCA. Clave primaria. |
| `acs` | string | Área de Concesiones de Salmónidos (**84** valores distintos; ver nota). |
| `origen_acs` | string | Qué fuentes sostienen la etiqueta: `cc`, `b1`, `b2` o combinación con `+`. |
| `region` | string | Región administrativa (`X`, `XI`, `XII`). Nula en 8 centros que no están en `Hoja3`. |
| `macrozona` | string | Macrozona según la planilla. Coherente con `region` donde ambas existen. |
| `sitio_ancla` | bool | `true` si el centro es uno de los sitios de caso/control del catálogo. |

## `dim_acs` — áreas de concesiones

| Columna | Tipo | Descripción |
|---|---|---|
| `acs` | string | Clave primaria. **84 filas**. |
| `region` | string | Región administrativa. |
| `n_centros` | int | Número de centros en la ACS. |

### Nota sobre el conteo de ACS: 83 no es el número correcto

La hoja `Centros de cultivo` trae **82** etiquetas de ACS distintas (una de ellas es `SIN ACS`), y la
documentación previa hablaba de 83. El número real de áreas operativas es **84**, por dos motivos:

1. **`43` está desdoblada en `43A` y `43B`.** `Centros de cultivo` usa `43` para 8 centros; `Hoja3` los
   separa (4 y 4). Son áreas distintas y el evento de octubre de 2026 afectó a ambas, así que agregarlas
   ocultaría justo la distinción que importa.
2. **`58` no aparece en `Centros de cultivo`:** el centro `120123` figura como `SIN ACS`, pero ambos
   bloques de `Hoja3` le asignan `58`.

En sentido inverso, **`62` no existe en `Hoja3`**: sus 3 centros (`120099`, `120100`, `120105`) solo están
en `Centros de cultivo` y no tienen región. Se incluye en `dim_acs` con `region` nula y `n_centros = 3` (la suma de 84 ACS sigue siendo 1.354), pero queda marcada para revisión manual antes de usarla como unidad geográfica.

**Ninguna hoja por sí sola cubre las 1.354 filas.** Cualquier conteo que se publique debe salir de
`reports/spike/C1_crosswalk.parquet`, no de un `value_counts` sobre la hoja cruda.

## `dim_sitio_c4` — catálogo de sitios de caso y control

Evidencia C4 (`reports/spike/C4_sites.csv`); une los centros con la ACS, coordenadas y fuentes. Una fila por centro × evento, con `rol` `caso` o `control`. En total 21 filas: 3+2 en Reloncaví, 5+2 en Comau y 7+2 en Magallanes.

| Columna | Tipo | Nulos | Descripción |
|---|---|---|---|
| `evento` | string | no | `reloncavi_2016`, `comau_2021` o `magallanes_2026`. |
| `rol` | string | no | `caso` (ACS afectada) o `control` (ACS vecina no nombrada en la fuente del evento). |
| `centro` | string | no | Código de centro SERNAPESCA/SUBPESCA. |
| `acs` | string | no | ACS del centro; coincide con `acs_final` de C1 para los 21 centros. |
| `nombre_sitio` | string | no | Topónimo de la concesión (SUBPESCA). |
| `comuna` | string | no | Comuna de la concesión (SUBPESCA). |
| `titular` | string | no | Titular actual en SUBPESCA; contexto, no parte de la definición del caso. |
| `lat`, `lon` | float | no | Centroide de la concesión en WGS84; no es punto de navegación. |
| `fuente_centro_acs` | string | no | Planilla FAN + crosswalk C1. |
| `fuente_evento` | string | no | Noticia/paper que define la ACS afectada. |
| `fuente_control` | string | sí | Solo para controles: por qué se eligió la ACS vecina (ausencia de reporte, no prueba negativa). |
| `fuente_ubicacion` | string | no | MapServer de SUBPESCA consultado. |
| `nota` | string | sí | Limitaciones de la fila (p. ej. centro representativo de una ACS). |

## Umbrales de nocividad (referencia para el índice)

Fuente: hoja `Listado microalgas`, con respaldo en Res. Ex. N° 2198 y N° 6073 (2018). **Son umbrales de declaración de contingencia, no de mortalidad** (ver ADR-08).

| Columna | Tipo | Descripción |
|---|---|---|
| `taxon` | string | Especie o género. |
| `limite_cel_ml` | float | Límite referencial en células/mL. |
| `mecanismo` | string | `ictiotoxica` o `danio_branquial`. |
| `definicion` | string | Siempre `nocividad_referencial`. |

## `fact_evento` — catálogo de eventos

Columnas definidas en ADR-06 y PLAN.md §7.5.

| Columna | Tipo | Nulos | Descripción |
|---|---|---|---|
| `event_id` | string | no | Identificador estable. |
| `taxon` | string | sí | Especie o género. |
| `tipo` | string | no | `bloom`, `mortalidad` o `declaracion`. |
| `fecha_inicio`, `fecha_fin` | date | sí | Fechas del evento. |
| `region`, `comuna`, `acs`, `centros` | string | sí | Localización. |
| `toneladas` | float | sí | Cifra de toneladas. |
| `definicion_toneladas` | string | sí | `retiradas`, `mortalidad_estimada` o `biomasa_afectada`. |
| `celulas_max` | float | sí | Máximo de células/mL. |
| `umbral_referencia` | float | sí | Umbral oficial contra el que se compara. |
| `fuente_url` | string | no | URL de la fuente. |
| `cita_verbatim` | string | no | Texto textual que respalda los campos. Sin esto, los campos son `null`. |
| `confianza` | string | no | `alta`, `media` o `baja`. |
| `revision_humana` | bool | no | `true` en todo el catálogo publicado. |

## `fact_ambient_site_week` — tabla semanal (se crea en S3)

| Columna | Descripción |
|---|---|
| `site_key` | `codigo_centro` o celda, según la unidad de análisis. |
| `week_start` | Lunes de la semana de emisión. |
| `available_at` | Timestamp a partir del cual el dato era visible (ver ADR-04). |
| `chl_300m`, `chl_4km` | Clorofila y su anomalía z. |
| `sst`, `sal`, `mld` | Variables físicas de GLORYS12V1. |
| `wind`, `ssrd`, `tp7d` | Variables de ERA5. |
| `risk_level` | `normal`, `vigilancia` o `alerta`. |
| `explicacion` | Contribución de cada variable al nivel. |
