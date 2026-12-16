# Fuentes: qué está verificado y qué no

Regla del proyecto: **toda cifra del README y del PLAN tiene una fila aquí con URL y fecha de consulta.** Lo que no se pudo verificar se marca explícitamente y no se usa en el discurso público.

Última revisión: **16-dic-2026**.

## 1. Datos satelitales y climáticos

| Fuente | Identificador | Cobertura | Estado |
|---|---|---|---|
| Copernicus Marine — CHL 300 m mensual | `OCEANCOLOUR_GLO_BGC_L4_MY_009_104`, `cmems_obs-oc_glo_bgc-plankton_my_l4-olci-300m_P1M` | 2016-04 → 2026-10 (127 pasos) | ✅ Verificado — **fijar versión `202211`**: la reprocesión `202611` anula abr/jul-2016 a nivel global (ver `reports/spike/C2.md`) |
| Copernicus Marine — CHL 4 km diario | `OCEANCOLOUR_GLO_BGC_L4_MY_009_104`, `..._my_l4-multi-4km_P1D` | 1997-09-06 → 2026-12-06 | ✅ Verificado |
| Copernicus Marine — NRT 4 km diario | `OCEANCOLOUR_GLO_BGC_L4_NRT_009_102`, `cmems_obs-oc_glo_bgc-plankton_nrt_l4-gapfree-multi-4km_P1D_202311` | 2023-10-01 → 2026-12-13 (1.170 días) | ✅ Verificado — feed del corte operativo del monitor (**C3 GO**, latencia observada 1,96 días; ver `reports/spike/C3_latency.md` y `reports/operacion_nrt.md`). El dataset `multi-4km_P1M` del mismo producto es mensual, no diario |
| Copernicus Marine — NRT 300 m mensual | `OCEANCOLOUR_GLO_BGC_L4_NRT_009_102` | solo oct–nov 2026 | ⚠️ Historial insuficiente |
| Climatología diaria 4 km | `cmems_obs-oc_glo_bgc-plankton_my_l4-multi-climatology-4km_P1D_202311` | referencia 2008 | ✅ Verificado |
| GLORYS12V1 | `GLOBAL_MULTIYEAR_PHY_001_030` | 1993 → presente | ✅ Ingestado 2016-01→2026-10 (130 meses; superficie y ~21,6 m) |
| PHY operacional | `GLOBAL_ANALYSISFORECAST_PHY_001_024` | últimos ~2 años | ✅ Ingestado 2024-11→2026-10 (24 meses; superficie y ~21,6 m) |
| ERA5 / ERA5T | CDS (`derived-era5-single-levels-daily-statistics`) y respaldo [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) (`models=era5`) | 1940 → presente | ✅ Verificado — backfill 2016–2026 por Open-Meteo tras la cola del CDS; equivalencia validada contra el piloto oficial CDS 2021-04 (viento corr 0,99999) |

**Acceso:** zarr S3 anónimo, sin cuenta. Los buckets **no son estables** (`mdl-arco-time-043` para MY, `mdl-arco-time-044` para NRT) y el nombre del producto lleva un sufijo mensual. Se leen desde el `dataset.stac.json` de cada ítem; nunca se hardcodean.

## 2. Umbrales y centros de cultivo (SERNAPESCA)

**Planilla de seguimiento de contingencia FAN**
`https://www.sernapesca.cl/app/uploads/2018/03/planilla_seguimiento_contingencia_fan_v20260312.xlsx`
Consultada 14-dic-2026 · HTTP 200 · 270.486 B · versión diaria en la URL.

| Hoja | Contenido | Uso |
|---|---|---|
| `1. Información general` | Instrucciones y glosario | Contexto |
| `2. Seguimiento diario FAN` | Plantilla vacía (A1:AH1000) | Esquema de campos a replicar |
| `Listado microalgas` | 22 especies con límite referencial cél/mL | Umbrales del índice |
| `Centros de cultivo` | **1.354 filas** (código, ACS, macrozona) | `dim_centro` |

**1.354 centros de cultivo · 83 ACS distintas.** Es la fuente que reemplaza a las concesiones de SUBPESCA como unidad de análisis.

Respaldo normativo de los umbrales: **Res. Ex. N° 2198** y **Res. Ex. N° 6073** (2018), citadas en la propia planilla. El texto de la 6073 no está disponible en línea (URL 404 al intentarlo); se cita como referencia indirecta.

### Catálogo de sitios de caso y controles (C4)

**Concesiones de Acuicultura de Salmones — SUBPESCA**
`https://geoportal.subpesca.cl/server/rest/services/IDE_PUBLICO/SRMPUB_ACUICULTURA_SALMONES/MapServer/0`
Consultada 14-dic-2026 · HTTP 200 · 1.326 polígonos / 1.321 centros únicos · campos `N_CODIGOCENTRO`, `AGRUPCONCESIONESID`, `TOPONIMIO`, `COMUNA`, `TITULAR`, coordenadas WGS84.

Cruce con los 1.354 centros de la planilla SERNAPESCA: **1.271 con geometría** en SUBPESCA, de los cuales **1.191 coinciden en ACS** y **80 difieren**. Para C4 se usan los centros elegidos, todos con ACS coincidente; la ACS de trabajo sigue siendo `acs_final` de C1. Las coordenadas son centroides de concesión, no puntos de navegación.

**Noticias SERNAPESCA para la selección de casos (consultadas 14-dic-2026)**
- Comau 2021, ACS 17A y 6 centros: `https://www.sernapesca.cl/noticias/sernapesca-informa-contingencia-por-floraciones-algales-nocivas-fan-en-la-acs-17a-de-la/` (2-abr-2021).
- Reloncaví = ACS 2: `https://www.sernapesca.cl/noticias/sernapesca-activa-vigilancia-preventiva-ante-deteccion-de-microalgas-en-el-seno-de/` (24-oct-2019) y `https://www.sernapesca.cl/noticias/sernapesca-mantiene-vigilancia-en-seno-de-reloncavi-por-floraciones-algales-nocivas-que/` (29-nov-2023).
- Magallanes 2026, ACS 43A/43B y "Taraba 7 y 8": `https://www.sernapesca.cl/noticias/sernapesca-informo-activacion-de-planes-de-contingencia-por-floracion-algal-nociva-en-la-region-de-magallanes/` (8-oct-2026), `https://www.sernapesca.cl/noticias/sernapesca-fiscaliza-el-manejo-y-traslado-de-mortalidades-asociadas-a-evento-de-floracion-algal-en-centros-de-cultivo-de-magallanes/` (9-oct-2026), `https://www.sernapesca.cl/noticias/sernapesca-informo-el-termino-de-la-contingencia-de-mortalidades-masivas-por-fan-en-magallanes/` (14-oct-2026, cierre 917,79 t).

Los controles se definen como centros de una ACS vecina que la fuente del evento no menciona: es **ausencia de reporte, no prueba negativa**. Ver `reports/spike/C4.md`.

## 3. Eventos y evidencia científica

| Evento | Cifra | Fuente |
|---|---|---|
| Reloncaví 2016 | US$ 800 M · mayor mortalidad de peces cultivados registrada | Mardones et al. 2021, *STOTEN* 766, [10.1016/j.scitotenv.2020.144383](https://doi.org/10.1016/j.scitotenv.2020.144383) |
| Reloncaví 2016 | Condiciones hidroclimáticas del bloom | León-Muñoz et al. 2018, *Sci Rep* 8, [10.1038/s41598-018-19461-4](https://doi.org/10.1038/s41598-018-19461-4) |
| Comau 2021 | 4.120 t retiradas = 95 % en ACS 17A (~4.337 t) | SERNAPESCA, reporte 20-abr-2021 |
| Comau 2021 | ~70 mg/L in-situ · ~70.000 cél/mL | Pinto-Torres et al. 2022, [10.5281/zenodo.7032991](https://doi.org/10.5281/zenodo.7032991) |
| Magallanes 2026 | 917,79 t · ACS 43A/43B · contingencia cerrada 14-oct-2026 | SERNAPESCA |
| Umbrales salmón | Cuantificación de umbrales de nocividad | Montes et al. 2018, *Harmful Algae*, [10.1016/j.hal.2018.05.004](https://doi.org/10.1016/j.hal.2018.05.004) |
| Chiloé 2016 (evento distinto) | Influencia del vertimiento de salmones muertos | Armijo et al. 2020, *MPB*, [10.1016/j.marpolbul.2019.110603](https://doi.org/10.1016/j.marpolbul.2019.110603) |

**Nota S5 (16-dic-2026):** Mardones et al. (2021) y León-Muñoz et al. (2018) sitúan el evento de Reloncaví 2016 en el **verano austral 2016 (febrero–marzo)**, no en abril. La etiqueta histórica `reloncavi_2016`/“abril-2016” usada en C2/C4/S3 se conserva por trazabilidad; la fecha de referencia del backtest S4 se corrigió a 2016-03-01. Ver `reports/event_catalog.md`.


### Ampliación histórica de eventos (catalogo S5, 16-dic-2026)

- Chiloé 2019 (Pilpilehue, ACS 10B): https://www.sernapesca.cl/noticias/sistema-de-alerta-temprana-de-sernapesca-mortalidad-masiva-por-fan-afecta-centro-en-la-isla/ (15-mar-2019).
- Quellón 2020 (Tepun, ACS 12A): https://www.sernapesca.cl/noticias/sernapesca-refuerza-fiscalizaciones-para-verificar-el-retiro-de-la-mortalidad-masiva-de/ (6-abr-2020).
- Aysén 2022: https://www.sernapesca.cl/noticias/aysen-sernapesca-actualiza-estado-de-la-contingencia-de-mortalidad-masiva-por-fan/ (13-ene-2022).
- Reloncaví 2023: https://www.sernapesca.cl/noticias/sernapesca-mantiene-vigilancia-en-seno-de-reloncavi-por-floraciones-algales-nocivas-que/ (29-nov-2023).
- Hornopirén 2024 (ACS 17B): https://www.sernapesca.cl/noticias/sernapesca-activa-vigilancia-por-floracion-algal-nociva-en-la-agrupacion-de-concesiones-de-salmonidos-17b/ (19-abr-2024).
- Aysén 2024 (Isla Victoria): https://www.sernapesca.cl/noticias/sernapesca-aysen-informo-que-las-empresas-retiraron-el-total-de-la-mortalidad-de-peces-por-evento-fan/ (9-ene-2024).
- In-situ Comau 2021: Pinto-Torres et al. 2022, https://zenodo.org/records/7032991.

### Hallazgo que sostiene el ADR-08

Mardones et al. (2021) concluye, textualmente en su abstract, que **"no hay correlación entre la magnitud de la mortalidad de peces y la abundancia de células algales, ni con la edad de los peces"**. Es la razón por la que el índice alerta sobre *riesgo* y no estima daño, y por la que el pricing paramétrico tiene basis risk estructural.

## 4. No verificado — no usar en el discurso público

| Afirmación | Estado |
|---|---|
| Decreto de emergencia preventiva FAN nov-2026 → jun-2027 | ❌ Sin decreto ni resolución a la vista. Circula en resúmenes secundarios. **Fuera del pitch.** |
| Concesiones de acuicultura SUBPESCA (xls oct-2026) | ❌ Rutas clásicas 404. `datos.gob.cl` devuelve 0 resultados. Sustituido por los 1.354 centros de SERNAPESCA. |
| Mapa FAN de IFOP | ❌ No localizado como capa descargable. |
| Informes sanitarios SERNAPESCA 2025 | ❌ No descargados. |
| Texto de la Res. Ex. 6073-2018 | ❌ 404. Los umbrales se citan vía la planilla, que sí los contiene. |

## 5. Cómo se verificó

- DOIs contra la API de Crossref (`api.crossref.org/works/<doi>`) y DataCite para Zenodo.
- Disponibilidad de la planilla FAN con `curl -I` y apertura con `openpyxl` para contar filas y hojas.
- Cobertura y latencia leyendo los `dataset.stac.json` de cada ítem STAC de Copernicus, no de la documentación.
- `coverage_frac` del 300 m recortando el zarr real sobre el recuadro de Comau.

## 6. Cierre v1.0.0

La versión 1.0.0 documenta el monitor semanal, el resultado negativo del backtest y el catálogo de eventos. Las fuentes primarias y fechas de consulta de este documento siguen siendo la referencia; no se agregaron afirmaciones nuevas sin verificación. El informe técnico de cierre está en `reports/informe_tecnico.md`.
