# Diccionario de datos (esqueleto)

Se completa en S1–S2 a medida que se crean las tablas. Hasta ahora solo existen las definiciones estables, tomadas de las fuentes verificadas (`docs/fuentes.md`).

## `dim_centro` — centros de cultivo

Fuente: hoja `Centros de cultivo` de la planilla FAN de SERNAPESCA (1.354 filas).

| Columna | Tipo | Descripción |
|---|---|---|
| `codigo_centro` | string | Código del centro según SERNAPESCA. Clave primaria. |
| `acs` | string | Área de Concesiones de Salmónidos (83 valores distintos). |
| `macrozona` | string | Macrozona según la planilla. |
| `sitio_ancla` | bool | `true` si el centro es uno de los sitios de caso/control del catálogo. |

## `dim_acs` — áreas de concesiones

| Columna | Tipo | Descripción |
|---|---|---|
| `acs` | string | Clave primaria. 83 filas. |
| `region` | string | Región administrativa. |
| `n_centros` | int | Número de centros en la ACS. |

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
