# Plan del proyecto — Monitoreo semanal FAN y estudio de factibilidad (pivote S4)

**Versión:** v2 (14-dic-2026) · reemplaza a v1
**Modalidad:** **full-time, 8 semanas**
**Ficha origen:** [Notion — "Alerta temprana de floraciones algales nocivas"](https://app.notion.com/p/43208db507c281468fdcdc3ff343256c)
**Workspace:** `/Users/julio/Documents/Proyecto algas-DeepseekHS`

> **Nota de pivote (16-dic-2026).** El backtest as-of de S4 no cumplió el criterio pre-registrado de alerta temprana: 0/3 eventos evaluables con alerta a 7–14 días (`reports/backtest.md`). Por eso el proyecto deja de presentarse como alerta temprana: el producto vigente es el **Monitor semanal FAN** (nowcast con latencias explícitas) y el resultado se documenta como **estudio de factibilidad con resultado negativo** (`reports/s4_decision.md`, ADR-11, `docs/protocolo_monitoreo.md`). El texto siguiente conserva el plan v2 original como antecedente; donde describa alerta temprana, modo sombra de alerta o predicción a 1–14 días, se entiende superado por el pivote. S5 (catálogo de eventos) y S8 (cierre/reporte) se mantienen; S6 se reorienta a monitoreo y S7 queda exploratorio o se recorta.

> **Cambio de encuadre respecto a v1.** El proyecto deja de presentarse como "producto" y pasa a **piloto abierto con protocolo pre-registrado**. El objetivo no es "predecir FAN" sino **estimar el riesgo de un episodio FAN en una celda/concesión con horizonte de 1–14 días**, validado con 3 eventos y operando en modo sombra durante la temporada 2026-27. Esa reformulación es la que hace el proyecto defendible.

---

## 1. Resumen ejecutivo

**Qué es.** Un piloto abierto, reproducible y de costo cero que: (a) calcula un **índice de riesgo explicable** de anomalías FAN por celda/concesión en Los Lagos y Magallanes; (b) lo **valida honestamente** contra los eventos de 2016 (Reloncaví), 2021 (Comau) y 2026 (Magallanes); (c) mantiene un **catálogo de eventos trazable** extraído con LLM y revisado a mano; y (d) **opera en modo sombra** durante la temporada 2026-27, registrando predicciones antes de que ocurran los hechos.

**Qué NO es.** No es un sistema operacional oficial, no reemplaza a IFOP ni a SERNAPESCA, no clasifica especies por satélite, no vende seguros y no promete precisión estadística con n = 3.

**Los tres hallazgos que definen el diseño** (todos verificados con datos, ver §3):

1. **Resolución.** El producto de color del océano **diario** de Copernicus Marine es de **4 km**; el de **300 m es mensual**. Los fiordos de Los Lagos miden 1–4 km de ancho. Medido sobre Comau en abril 2021 (evento real de >6.000 t): el **diario 4 km dio máximo 1,70 mg/m³** en el recuadro; el **mensual 300 m dio 69,84 mg/m³**. El evento es invisible en el producto diario y evidente en el de 300 m. → **Arquitectura híbrida obligatoria** (ADR-01).
2. **Etiquetas.** 3 eventos documentados en 10+ años. Insuficiente para un clasificador supervisado. → **Detección de anomalías + índice explicable + evaluación por casos** (ADR-02).
3. **El target tiene dos definiciones distintas.** SERNAPESCA fija umbrales de **nocividad referencial** por especie en cél/mL (*Heterosigma* >20, *Pseudochattonella* cf. *verruculosa* >50, *Alexandrium* >300), que marcan cuándo **declarar contingencia**, no cuándo mueren peces. En Comau 2021 el bloom llegó a ~70.000 cél/mL: **3.500× el umbral**. Y Mardones et al. (2021) concluye que **no hay correlación entre abundancia algal y magnitud de mortalidad**. → El índice alerta sobre **riesgo**, no estima daño (ADR-08).

**Veredicto.** Viable y con buen timing. 8 semanas full-time: **S0 = 15–20 dic 2026**, **v1.0 = 14 feb 2027**, con **lanzamiento público el 10 de enero** (clave para la ventana de entrevistas). El modo sombra sigue operando hasta junio 2027, gratis.

---

## 2. Decisiones de diseño (ADRs)

| # | Decisión | Motivo |
|---|---|---|
| **ADR-01** | **Fuente híbrida:** 300 m mensual (columna vertebral de fiordo) + 4 km diario (contexto y mesoescala) + física 1/12° + ERA5. Sentinel-3 OLCI crudo **fuera del MVP** | No existe L4 diario a 300 m; el de 4 km no ve fiordos (§3.1) |
| **ADR-02** | **Sin modelo supervisado.** Anomalía robusta (z sobre log-CHL) + reglas transparentes; Isolation Forest solo como comparación no supervisada | n = 3 eventos |
| **ADR-03** | Producto de alerta **semanal** en fiordos; "nowcast", no "pronóstico" | Coherente con resolución y latencia reales |
| **ADR-04** | **Backtest "as-of"**: cada predicción simulada usa solo datos con timestamp ≤ momento simulado | Sin esto el backtest tiene leakage y es ficción |
| **ADR-05** | **Modo sombra con protocolo pre-registrado y público** antes de operar | Convierte 3 casos en prueba prospectiva; es el activo de portafolio más fuerte |
| **ADR-06** | Catálogo FAN vía **LLM con cita verbatim obligatoria** + golden set humano; el LLM **nunca** calcula el índice | Evita alucinaciones; GenAI evaluada, no decorativa |
| **ADR-07** | **Separar `risk_index` (rico, semanal, explicable) de `parametric_trigger` (fijo, simple, auditable)** | Es el estándar de diseño de seguros paramétricos |
| **ADR-08** | El índice **alerta sobre riesgo**, no estima pérdida esperada | No hay correlación abundancia↔mortalidad (Mardones 2021) |
| **ADR-09** | Datos crudos en **Parquet/Zarr local o GCS**; **marts en Parquet**, BigQuery solo como demo si se activa facturación | Evita el sandbox de BigQuery (sin DML, tablas expiran a 60 días) |
| **ADR-10** | **Costo cero.** Sin servicios always-on; Streamlit Community Cloud; Dagster local + GitHub Actions | El cuello de botella es el tiempo, no el dinero |

---

## 3. Evidencia verificada (14-dic-2026)

Todo lo de esta sección fue comprobado contra las fuentes, no copiado de la ficha.

### 3.1 El problema de resolución

| Lugar | Ancho típico | Píxeles de 4 km | Píxeles de ~300 m |
|---|---|---|---|
| Canal Messier / Comau | ~1 km | 0,25 | ~2 |
| Seno de Reloncaví | 3–10 km | 0,75–2,5 | ~6–20 |
| Canal de Chacao | ~2 km | 0,5 | ~4 |
| Golfo de Ancud | ~20 km | 5 | ~40 |

**Prueba empírica (recuadro Comau: lat −42,75…−42,30; lon −72,85…−72,40):**

| Producto | Fecha | Píxeles válidos | Señal |
|---|---|---|---|
| MY diario 4 km (`..._gapfree-multi-4km_P1D`) | 2021-04-01 | 16 de 110 | máx **1,70 mg/m³** |
| MY 300 m mensual (`..._olci-300m_P1M`) | abril 2021 | 1.258 de 6.561 (19 %) | máx **69,84 mg/m³**; 15,7 % >20; 1,1 % >50 |
| Serie diaria 4 km, feb–may 2021 | 120 días | ~25 % del total | media espacial 0,35–29,96 mg/m³, saltos día a día |

El valor in-situ publicado para el mismo evento es ~70 mg/L en superficie (Pinto-Torres et al. 2022): el producto de 300 m lo reproduce, el de 4 km no. *Caveat: se compara un día contra una composición mensual; no es manzana con manzana, pero el contraste es demasiado grande para ser artefacto.*

### 3.2 Cobertura y latencia reales (medidas hoy)

| Producto | Cobertura | Latencia |
|---|---|---|
| MY diario 4 km | 1997-09-06 → 2026-12-06 | **~8 días** |
| NRT diario 4 km | **2023-10-01** → 2026-12-13 | **~1 día** |
| MY 300 m mensual | 2016-04 → **2026-10** | ~2 meses |
| NRT 300 m mensual | solo 2 meses (oct–nov 2026) | — |
| Climatología diaria 4 km precomputada | disponible | — |

**Consecuencias:** (a) **el NRT no puede validar 2016 ni 2021** — solo 2026 y el modo sombra; (b) el backtest histórico usa MY y debe modelar **su** latencia (~8 días) en el as-of, no la del NRT; (c) **octubre 2026 está cubierto por el 300 m mensual**, así que Magallanes se puede analizar a 300 m — es validación externa real; (d) la climatología precomputada sirve como **baseline independiente**.

### 3.3 Umbrales oficiales de nocividad (SERNAPESCA)

Fuente: planilla de seguimiento de contingencia FAN de SERNAPESCA, hoja "Listado microalgas", con respaldo en Res. Ex. N° 2198 y N° 6073 (2018).

| Especie | Límite referencial (cél/mL) | Mecanismo |
|---|---|---|
| *Heterosigma akashiwo* | **>20** | Ictiotóxica |
| *Pseudochattonella* cf. *verruculosa* | **>50** | Ictiotóxica |
| *Pseudochattonella* spp. | **>10** | Ictiotóxica |
| *Karenia* spp. / *K. mikimotoi* | **>40** | Ictiotóxica |
| *Karlodinium* cf. *australe* | **>500** | Ictiotóxica |
| *Alexandrium catenella* | **>300** | Ictiotóxica |
| *Chaetoceros convolutus* / *cryophilus* | **>5** | Daño branquial |
| *Leptocylindrus minimus* | **>2000** | Daño branquial |

Son umbrales de **declaración de contingencia**, no de mortalidad. El catálogo debe guardar siempre **cuál definición** usa cada cifra.

### 3.4 Correcciones a la ficha

| Afirmación de la ficha | Verificación |
|---|---|
| "paper STOTEN 2016" | Es **Mardones et al. 2021**, *STOTEN* 766, DOI [10.1016/j.scitotenv.2020.144383](https://doi.org/10.1016/j.scitotenv.2020.144383) — "the largest farmed fish mortality ever recorded in the world… US$ 800 M". **Suarez es el 4.º autor, no el primero.** Complementario (no sustituto): [León-Muñoz et al. 2018](https://doi.org/10.1038/s41598-018-19461-4), *Sci Rep*, condiciones hidroclimáticas |
| "2016: Chiloé" | El evento de *Pseudochattonella* fue en el **Seno de Reloncaví**. **Chiloé 2016 fue *Alexandrium***, que afectó a la pesca artesanal y terminó en el vertimiento de salmones (Armijo et al. 2020) — otro evento, otro impacto |
| "2021: Comau, >6.000 t" | ✅ Correcto. SERNAPESCA (20-abr-2021): 4.120 t retiradas al 19-abr = 95 % en ACS 17A (≈4.337 t). **"Retiradas" ≠ "pérdida total"**: guardar cifra + definición + fuente |
| "oct-2026: 917 t Magallanes" | ✅ **917,79 t**, ACS 43A/43B, Multiexport Patagonia, contingencia cerrada 14-oct-2026 |
| "emergencia preventiva nov-2026 → jun-2027" | **Sin verificar.** Se mantiene "según ficha" y **no se usa en el pitch** hasta tener el decreto o resolución |
| "concesiones SUBPESCA (xls)" | URLs clásicas **404**. Alternativa sólida encontrada: SERNAPESCA publica **1.354 centros con código, ACS y macrozona** (§3.5) |

### 3.5 Fuente nueva: planilla FAN de SERNAPESCA

`https://www.sernapesca.cl/app/uploads/2018/03/planilla_seguimiento_contingencia_fan_v20260312.xlsx` (200 OK, ~270 KB, versionada por fecha)

| Hoja | Contenido | Uso |
|---|---|---|
| Listado microalgas | Umbrales por especie + mecanismo + respaldo normativo | **Target y justificación de umbrales** |
| Centros de cultivo | **1.354 centros** con código, ACS (83 distintas) y macrozona | **Crosswalk centro↔ACS**; reduce el riesgo de concesiones |
| Seguimiento diario FAN | Esquema in-situ: coords UTM, Secchi, turbidez, cielo, conteo por especie | Define qué ground truth existe y habría que conseguir |
| Información general | Ficha por centro: empresa, especie, biomasa, resolución | Estructura del catálogo |

---

## 4. Alcance

**Dentro (v1.0):**
- Ingesta reproducible: CHL 4 km diario (MY+NRT), CHL 300 m mensual (MY+NRT), GLORYS12V1, física operacional, ERA5, centros/ACS.
- Índice de riesgo **semanal** por sitio con 3 niveles (normal / vigilancia / alerta) y **explicación de variables contribuyentes**.
- **Backtest as-of** de los 3 eventos: recall por evento, lead time, carga de alertas, comparación contra baseline de clorofila sola, sensibilidad.
- **Catálogo de eventos** con citas verbatim, esquema validado, golden set y evaluación.
- **Dashboard público** + boletín semanal. API solo si el tiempo alcanza (nice-to-have).
- **Protocolo pre-registrado** del piloto + **modo sombra** 2026-27.
- **Nota de diseño de seguro paramétrico** (3–4 pp): índice, trigger, payout, basis risk. Sin pricing comercial.
- Paquete de portafolio: repo, reporte técnico, video 3 min, 2 posts, bullets de CV.

**Fuera (fase 2 o nunca):**
- Alertas oficiales o uso 24/7; clasificación de especies o toxicidad por satélite.
- Venta, suscripción o pricing comercial de seguros; validación regulatoria CMF.
- **Procesamiento de Sentinel-3 OLCI crudo o Sentinel-2** (justificado en ADR-01 y §3.1: el 300 m L4 ya demuestra la señal; procesar crudo es un proyecto aparte).
- Expansión a otras regiones; integración con sensores o sistemas de la industria; app móvil.

---

## 5. Arquitectura y stack de costo cero

```
Copernicus Marine (zarr S3 anónimo)     CDS/ERA5        SERNAPESCA        SUBPESCA/IDE
  ├ MY/NRT CHL 4 km diario               ERA5 diario     1.354 centros     concesiones
  ├ MY/NRT CHL 300 m mensual             (viento, ssrd,  umbrales FAN      (respaldo)
  ├ Climatología diaria 4 km              tp, t2m)       planilla seguim.
  └ GLORYS12V1 + PHY operacional
                 │
                 ▼  Dagster local (assets, particiones, schedules) + GitHub Actions (CI)
      DATA LAKE: Parquet/Zarr recortado 40–56°S, 66–78°O (local / GCS free tier)
        ├ raw/      snapshots versionados con fecha de descarga
        ├ staging/  flags, enmascarado, grillas de sitios
        └ marts/    dim_centro, dim_acs, fact_ambient_site_week,
                    fact_anomaly_site_week, risk_site_week, dim_evento, triggers
                 │
                 ▼  Python: climatología → anomalía → índice → backtest as-of
                 ├─ Gemini API free tier: extracción del catálogo (con citas) + RAG
                 ▼
      Streamlit Community Cloud (dashboard + boletín)  ·  FastAPI/Cloud Run (opcional)
```

**Estructura de repo**

```
├── PLAN.md                    ← este documento
├── README.md                  ← con resultados y figuras
├── docs/
│   ├── adr/                   ← ADR-01…10
│   ├── protocolo_spike.md     ← S0: chequeos + umbrales del go/no-go
│   ├── protocolo_piloto.md    ← S4: PRE-REGISTRO (público, con hash y fecha)
│   ├── data_dictionary.md
│   ├── backlog.md             ← épicas + tickets + criterios de aceptación
│   └── fuentes.md
├── src/fan_risk/
│   ├── ingest/       copernicus.py, era5.py, centros.py
│   ├── features/     anomaly.py, physical.py
│   ├── risk/         index.py, triggers.py
│   ├── eval/         backtest_asof.py, metrics.py
│   ├── llm/          extract.py, prompts.py, validate.py
│   └── pricing/      scenarios.py
├── dagster_project/  assets/, schedules/
├── notebooks/        00_spike, 01_comau_2021, 02_reloncavi_2016, 03_magallanes_2026, 04_backtest
├── dashboard/app.py
└── tests/
```

**Stack:** Python 3.12 + `uv` · `xarray`/`zarr`/`dask` · Dagster · Gemini free tier · Streamlit Community Cloud · GitHub Actions · Parquet · sin GPU.

---

## 6. Datos

| Fuente | Uso | Acceso | Notas |
|---|---|---|---|
| MY `..._plankton_my_l4-gapfree-multi-4km_P1D` | Contexto regional diario | zarr anónimo ✅ | 25 % válidos en fiordo; ruidoso día a día |
| MY `..._plankton_my_l4-olci-300m_P1M` | **Columna vertebral de fiordo** | zarr anónimo ✅ | 19 % válidos; 2016-04 → 2026-10; incluye PFT |
| NRT equivalentes 4 km / 300 m | Operación 2026 + sombra | zarr anónimo ✅ | 4 km desde 2023-10 (latencia ~1 d); 300 m solo 2 meses |
| Climatología diaria 4 km | Baseline independiente | zarr anónimo ✅ | Evita reconstruir climatología |
| `GLOBAL_MULTIYEAR_PHY_001_030` (GLORYS12V1) | Física histórica 1993– | CMEMS (registro) | Consistente para climatologías |
| `GLOBAL_ANALYSISFORECAST_PHY_001_024` | Física operacional | CMEMS | 1/12°; ventana 2 años: **no cubre 2016/2021** |
| ERA5 / ERA5T (CDS) | Viento, radiación, lluvia, T | CDS API (gratis) | 0,25°; ERA5T para casi-tiempo-real |
| Planilla FAN SERNAPESCA | Umbrales + 1.354 centros/ACS | XLSX directo ✅ | Versionada por fecha; guardar snapshot |
| SERNAPESCA (resoluciones, noticias) | Catálogo de eventos | Scraping + revisión | Res. Ex. N° 2198 y 6073 (2018) |
| IFOP: SIOM, boletines semanales, CREAN | Validación in-situ | Web/PDF ✅ | Parseo con LLM + revisión |
| Zenodo 7032991; Mardones 2021; León-Muñoz 2018; Montes 2018 | Evidencia y umbrales | Abierto | El de Zenodo es abstract, no dataset |
| CHONOS/IFOP, datos abiertos MMA | Ground truth alternativo | A explorar | Sin dependencia de contactos |

**Volumen.** Recorte 40–56°S / 66–78°O: a 4 km ≈ 150 mil píxeles-día por variable; 10 años ≈ 5,5×10⁸ valores (pocos GB). A 300 m la grilla es **~40×** más densa → guardar **buffers alrededor de centros** (5–10 km) y mosaicos mensuales por ACS, no el recorte completo.

**Regla de oro.** Nada entra sin `dataset_id`, versión, fecha de descarga, `flags` y `coverage_frac`. **Nunca** se imputa un píxel de fiordo sin marcarlo. Cobertura insuficiente ⇒ estado **"sin dato"**, jamás "riesgo bajo" por defecto.

---

## 7. Metodología

### 7.1 Anomalía de clorofila

```
y     = log10(CHL + 0.1)
clim  = mediana(y | día del año ± 15, años base)
spread= 1.4826 · MAD(y | misma ventana)
z     = (y − clim) / max(spread, z_floor)
anom_ratio = CHL / p90_clim
```

- **Persistencia:** días consecutivos con z > 2; para 300 m, **semanas/meses** consecutivos.
- **Agregación por sitio:** buffer circular sobre el centro; p50, p90, fracción de píxeles anómalos, fracción >10 y >20 mg/m³ (justificadas con Montes et al. 2018).
- `flags` y `CHL_uncertainty` excluyen píxeles dudosos; enmascarado de tierra.
- Se reporta `n_valid_pixels` y `coverage_frac` por sitio-periodo.

### 7.2 Features físicas y atmosféricas

SST y su anomalía · **estratificación** (Δdensidad 0–20 m o ΔT superficie–20 m) · **viento** (intensidad y rachas; calma favorece agregación superficial) · **radiación** (`ssrd`) · **precipitación acumulada 7–14 d** (la sequía es el precursor hidroclimático de 2016 y 2021) · **salinidad superficial** (~24 en 2021) · MLD y corrientes como contexto de retención.

> **Nota de implementación S3:** el viento y la radiación se extraen de ERA5 `daily-statistics` como **media diaria** y precipitación como **suma diaria**; no hay rachas en esta fuente. `wind` es `hypot(u10, v10)` y `tp7d` la suma móvil de 7 días; no se imputan huecos.

### 7.3 Índice de riesgo (v0, explicable)

Reglas con pesos documentados y versionados en YAML:

| Nivel | Condición operativa |
|---|---|
| **Normal** | Sin señal, o cobertura insuficiente (se marca `sin_dato`) |
| **Vigilancia** | Anomalía moderada **o** ≥2 precursores fuertes (calma + radiación + baja lluvia + estratificación) |
| **Alerta** | Anomalía fuerte **persistente** en el sitio (z > umbral durante ≥2 periodos) |

Cada nivel entrega **qué variables contribuyeron y cuánto** (explicabilidad obligatoria). Estacionalidad de otoño como modificador.

### 7.4 Backtest "as-of" (ADR-04)

Para cada fecha simulada *t*, la predicción solo puede usar datos con **timestamp de disponibilidad ≤ t**. Se modela la latencia real por producto (MY diario ≈ 8 días; 300 m ≈ 2 meses; ERA5T ≈ 5 días; NRT ≈ 1 día).

| Métrica | Definición |
|---|---|
| Recall por evento | ¿Hubo alerta en la ACS afectada en la ventana de 7–14 d previos? |
| Lead time | Días entre la primera alerta y la primera mortalidad reportada |
| Carga de alertas | % de sitio-semana en vigilancia/alerta **fuera** de eventos (2015–2025) |
| Acierto espacial | % de celdas en alerta que contienen centros efectivamente afectados |
| Comparación | vs. baseline "solo clorofila", vs. variables individuales, vs. azar |
| Sensibilidad | Barrido de umbrales de z y de persistencia |

**Se publica como estudio de casos + rangos. No se reporta AUC ni accuracy.** Si la señal no aparece, **se publica el resultado negativo** — vale más que forzar números.

### 7.5 Catálogo con LLM (ADR-06)

- **Esquema:** `event_id`, `taxon`, `tipo` (bloom / mortalidad / declaración), `fecha_inicio`, `fecha_fin`, `region`, `comuna`, `acs`, `centros`, `toneladas` + `definicion_toneladas`, `celulas_max` + `umbral_referencia`, `fuente_url`, `cita_verbatim`, `confianza`, `revision_humana`.
- **Regla anti-alucinación:** todo campo exige cita textual; sin cita ⇒ `null`. JSON validado con Pydantic y reintento.
- **Golden set:** 20–30 fragmentos etiquetados a mano; métricas por campo (F1 ≥ 0,90 en fechas/números/región) y **0 campos sin respaldo**.
- El LLM **extrae y redacta; nunca calcula el índice**.

### 7.6 Pricing paramétrico (nota de diseño, ADR-07)

- **`risk_index`** (rico, semanal, actualizable) ≠ **`parametric_trigger`** (fijo, simple, auditable, con datos públicos e independientes).
- **2–3 triggers alternativos** a evaluar. Ejemplo: *"anomalía extrema de CHL en 8 días en una celda predefinida, umbral y ventana fijados ex ante, payout escalonado, periodo de espera y exclusiones"*.
- **Frecuencia:** excedencias del trigger en la serie 1997–2026 (Bernoulli/Poisson con intervalos amplios).
- **Severidad:** toneladas × precio/kg por escenario; reportar rango completo, no un punto.
- **Basis risk:** para cada evento, ¿el trigger habría pagado? ¿cuánto vs. la pérdida real? Falsos positivos y negativos. **Aquí se apoya la no-correlación de Mardones 2021.**
- **Descargo:** no es producto de seguro, no es asesoría actuarial ni de inversión, no considera regulación CMF. La validación real se hace con un asegurador o corredor. Sin datos de pérdida por centro, **no hay prima comercial defendible**.

---

## 8. Protocolo del piloto (pre-registro público)

Este documento vive en `docs/protocolo_piloto.md`, se **publica y versiona antes de operar** (fin de S4) con **fecha y hash SHA-256** del contenido, y se registra su changelog. Cualquier cambio posterior se agrega como nueva versión fechada y justificada; la versión vigente queda enlazada desde el dashboard.

**Se fija ex ante:**

| Campo | Contenido |
|---|---|
| Área | Los Lagos (desarrollo y validación) + Magallanes (prueba externa) |
| Unidad | Celda/sitio y ACS; lista cerrada de centros publicada |
| Variables | CHL 300 m mensual, CHL 4 km diario, SST, salinidad, estratificación, viento, radiación, lluvia |
| Frecuencia | Actualización semanal; corte los lunes |
| Umbrales | Valores numéricos de z, persistencia y pesos, en YAML versionado |
| Definición de alerta | Nivel Alerta = evento a registrar en el scoreboard |
| Ventana de lead | 1–14 días |
| Métricas | Recall por evento, lead time, carga de alertas, acierto espacial, vs. baseline |
| Criterio de éxito | 3/3 eventos con fuentes · ≥1–2 eventos con alerta ≥7 d antes de la mortalidad · carga de alertas mejor que clorofila sola |
| Scoreboard | Registro público e inmutable de cada predicción semanal, con fecha de emisión |

**Modo sombra:** cada lunes se emite el boletín y se archiva la predicción **antes** de conocer el desenlace. Al cerrar la temporada se compara contra reportes públicos de SERNAPESCA/IFOP. **Ese scoreboard honesto es lo que distingue un piloto de un demo.**

**Disclaimer (en dashboard, boletín y repo):**

> Este es un ejercicio independiente de análisis de datos abiertos. **No es una alerta oficial ni reemplaza** a IFOP, SERNAPESCA ni a los programas de monitoreo de la industria. Los datos satelitales tienen latencia y cobertura parcial; la ausencia de alerta **no implica ausencia de riesgo**. No se identifica a empresas ni centros como "en riesgo". No constituye asesoría de ningún tipo. Código abierto bajo licencia MIT; contenido bajo CC-BY-4.0.

---

## 9. Plan de 8 semanas (full-time, ~40 h/sem)

**S0 = 15–20 dic 2026 · v1.0 = 14 feb 2027 · lanzamiento público = 10 ene 2027**

| Semana | Fechas | Foco | Entregable verificable |
|---|---|---|---|
| **S0** | 15–20 dic | **Spike de 3 días** + fundaciones | `docs/protocolo_spike.md` con los 4 chequeos numéricos (§9.1); memo go/no-go; repo público + CI; cuentas (CMEMS, CDS, Gemini, GCP si aplica); `docs/adr/` con ADR-01…10; **post #1: el hallazgo de resolución** |
| **S1** | 21–27 dic | Sitios y datos base | `dim_centro` (1.354) + `dim_acs` (83) limpias; crosswalk centro↔ACS; concesiones o respaldo; sitios de caso + controles; `data_dictionary.md`; `docs/backlog.md`; Dagster skeleton. **Go/no-go de datos** |
| **S2** | 28 dic–3 ene | Ingesta completa | Assets MY/NRT 4 km y 300 m, GLORYS12V1, PHY, ERA5; backfill 2016–2026; tests de calidad; Parquet particionado; climatología precomputada integrada |
| **S3** | 4–10 ene | Señal + casos | Anomalía + features; índices v0; **caso Comau 2021** y **caso Reloncaví 2016** con figuras; comparación 4 km vs 300 m documentada. **→ LANZAMIENTO PÚBLICO: repo + dashboard v0.1 + post #2 (10 ene)** |
| **S4** | 11–17 ene | Backtest as-of + protocolo | `backtest_asof.py`; informe con recall/lead time/carga; **`docs/protocolo_piloto.md` publicado con hash y fecha**; modo sombra arranca. **Go/no-go de señal** |
| **S5** | 18–24 ene | Catálogo LLM | Corpus (SERNAPESCA, IFOP, papers, prensa); extractor con citas + Pydantic; golden set 20–30; `reports/llm_eval.md`; `event_catalog.parquet` revisado |
| **S6** | 25–31 ene | Producto | Dashboard v1 (mapa por ACS, series, fichas de evento, metodología y límites); boletín semanal automatizado; API/FastAPI solo si el tiempo alcanza |
| **S7** | 1–7 feb | Pricing + prueba externa | Nota paramétrica (3–4 pp) con triggers, payout y basis risk; validación Magallanes 2026 a 300 m |
| **S8** | 8–14 feb | Cierre | Tests, docs, reporte técnico, video 3 min, 2 posts, bullets de CV/LinkedIn, **release v1.0** |
| *S9–10* | *15–28 feb* | *Opcional* | *Modo sombra en vivo, temporada de otoño; sin bloqueo de entrega* |

**Hitos de decisión:** fin S1 → ¿datos? · fin S4 → ¿señal? (si no, **no seguir por inercia**: documentar el resultado negativo o cambiar a un caso concreto de alta resolución) · fin S6 → demo operativa · fin S8 → entrega.

**Ritmo diario:** 5–6 h construcción · 1 h escritura/publicación · 1–2 h búsqueda de empleo. El lanzamiento del 10 de enero es deliberado: **debe existir algo público antes de las entrevistas de mediados de enero**.

### 9.1 Go/no-go del spike S0 (criterios numéricos)

Time-box: **3 días**. Se documenta en `docs/protocolo_spike.md` y el resultado se congela antes de empezar S1.

| # | Chequeo | Umbral para GO | Cómo se mide |
|---|---|---|---|
| **C1** | Crosswalk de centros | **≥ 95 %** de los 1.354 centros con ACS asignada (y las 83 ACS presentes) | Join de la hoja "Centros de cultivo"; se lista explícitamente el 5 % sin cruzar y por qué |
| **C2** | Cobertura del 300 m en los 3 eventos | **Cobertura ≥ 15 % de píxeles válidos** en el buffer de cada sitio ancla: Reloncaví abr-2016, Comau abr-2021, Magallanes oct-2026 | Recorte del zarr MY 300 m mensual + `flags`; se reporta `coverage_frac` por sitio |
| **C3** | NRT accesible y latencia medida | NRT 4 km descarga OK y **latencia observada ≤ 3 días** | Descarga del último chunk + comparación con `end_datetime` del STAC |
| **C4** | Universo de casos | **≥ 3 sitios de caso + 2 controles por evento**, con centro/ACS identificado y fuente | Catálogo mínimo a mano desde SERNAPESCA/IFOP |

**Regla de decisión:** si falla **C1 o C4** ⇒ no hay unidad de análisis ni casos: **pivote obligatorio antes de S1** (reformular el alcance a nivel de ACS o cambiar de región), no continuar por inercia. Si falla **C2** en un solo evento ⇒ ese evento pasa a "control/solo mensual" y el proyecto sigue con los restantes, documentándolo. Si falla **C3** ⇒ el modo sombra arranca con MY y latencia de 8 días, con esa restricción escrita en el protocolo.

El memo go/no-go (~1 página) registra: resultado de C1–C4, decisión (GO / GO con restricciones / PIVOTE), y las condiciones bajo las cuales se reconsidera.

---

## 10. Entregables y criterios de aceptación

| Área | Criterio (medible) |
|---|---|
| Datos | Pipeline reproducible desde cero en un comando; `coverage_frac` y nulos reportados por sitio-semana; ningún valor imputado sin marca |
| Señal | Backtest as-of de los 3 eventos con lead time y carga de alertas; comparación vs. baseline; parámetros versionados; **sin lenguaje de precisión con n = 3** |
| Catálogo | F1 ≥ 0,90 en campos estructurados del golden set; **0 campos sin cita**; revisión humana completa |
| Piloto | Protocolo publicado antes de operar, con **fecha y hash SHA-256**; scoreboard con ≥4 boletines emitidos; comparación contra reportes públicos |
| Producto | Dashboard público con datos de la semana; metodología y límites visibles; disclaimer en todas las vistas |
| Ingeniería | CI verde; tests de reglas y validaciones; **costo total US$0** |
| Documentación | `docs/protocolo_spike.md` con C1–C4 y memo go/no-go · `docs/backlog.md` con épicas, tickets y criterios de aceptación · `docs/protocolo_piloto.md` congelado y publicado · `docs/adr/` con ADR-01…10 |
| Portafolio | README entendible en 5 min; 2 posts; video 3 min; 3 historias de entrevista ensayadas |

---

## 11. Riesgos y mitigaciones

| Riesgo | P | I | Mitigación |
|---|---|---|---|
| Resolución/cobertura insuficiente en fiordos | Alta | Alto | Híbrido 300 m mensual + 4 km; producto semanal; reportar cobertura; caso ancla ya demuestra señal |
| Pocos eventos (n = 3) | Alta | Medio | Evaluación por casos + carga de alertas; sin métricas de clasificación; **modo sombra** como prueba prospectiva |
| Nubes, glint, aguas turbias | Alta | Medio | `flags`/`uncertainty`, composiciones mensuales, ventana de otoño, "sin dato" explícito |
| Leakage temporal | Media | **Alto** | **Backtest as-of** (ADR-04) + tests que verifican timestamps |
| Concesiones SUBPESCA inestables | Media | Medio | SERNAPESCA (1.354 centros + ACS) como fuente primaria; IDE; snapshot versionado |
| Alucinación del LLM | Media | Medio | Cita obligatoria, Pydantic, golden set, revisión humana |
| Sandbox BigQuery rompe el pipeline | Media | Medio | **Marts en Parquet**; BigQuery solo demo opcional (ADR-09) |
| Confusión con seguro real / CMF | Baja | Medio | Descargo doble (dashboard + nota); framing "diseño ilustrativo" |
| Scope creep | Media | **Alto** | Lista "fuera de alcance" §4; cambios solo por ADR |
| Solapamiento con IFOP SIOM | Media | Bajo | Posicionarse como independiente y reproducible; citarlos como insumo y validación |

---

## 12. Costos

| Ítem | Costo |
|---|---|
| Copernicus Marine, CDS/ERA5, datos públicos | US$0 |
| Cómputo | US$0 (tu equipo, sin GPU) |
| Almacenamiento | US$0 (local; GCS free tier si hace falta) |
| LLM (Gemini free tier) | US$0 con caché de resultados |
| Dashboard | US$0 (Streamlit Community Cloud) |
| **Total** | **US$0** |

Si se activa GCP: proyecto **nuevo y separado**, alerta de presupuesto, `min-instances=0`, sin NAT/LB/Cloud SQL/Composer.

---

## 13. Decisiones abiertas

1. **Emergencia preventiva 2026–2027:** queda "según ficha", **fuera del pitch** hasta tener el decreto o resolución.
2. **Dashboard:** Streamlit (recomendado) vs. Looker Studio.
3. **Idioma:** README bilingüe corto (ES/EN) + docs en español.
4. **Alcance del API:** nice-to-have; no bloquea la entrega.
5. **Notion:** página hija creada como espejo de solo lectura de esta v2 (fuente canónica = `PLAN.md`), actualizada solo en hitos.

---

## 14. Registro de cambios v1 → v2

| Cambio | Qué |
|---|---|
| **Añadido** | Backtest as-of (ADR-04) · Modo sombra + protocolo pre-registrado (ADR-05, §8) · Separación índice/trigger (ADR-07) · Umbrales SERNAPESCA + 1.354 centros · Nota del doble target y no-correlación abundancia↔mortalidad (ADR-08) · Advertencia sandbox BigQuery (ADR-09) · Fuentes nuevas (CHONOS/IFOP, MMA, planilla FAN) |
| **Modificado** | Spike 5 d → **3 d** · Geografía 2016: Chiloé → **Reloncaví** · Cita: Suarez → **Mardones et al. 2021** · Lanzamiento público movido a **S3 (10 ene)** · **Full-time 8 semanas** como ruta principal · Objetivo reformulado a "riesgo con horizonte 1–14 d" con tres capas separadas |
| **Degradado** | Pricing: de "módulo" a **nota de diseño 3–4 pp** sin Monte Carlo como centro · **Sentinel-3 OLCI crudo fuera del MVP** (justificado con datos) |
| **Mantenido** | Sin clasificador supervisado · Sin producto de seguro · Stack Copernicus + ERA5 + Dagster + LLM evaluado |
| **v2.1 (mismo día)** | S0 con **criterios numéricos C1–C4** y regla de pivote (§9.1) · `docs/protocolo_spike.md`, `docs/backlog.md` y `docs/protocolo_piloto.md` como entregables explícitos · protocolo pre-registrado **con hash y fecha** · criterio de aceptación de documentación en §10 |

---

## 15. Anexo — evidencia reproducible (14-dic-2026)

- MY diario 4 km: `https://s3.waw3-1.cloudferro.com/mdl-arco-time-043/arco/OCEANCOLOUR_GLO_BGC_L4_MY_009_104/cmems_obs-oc_glo_bgc-plankton_my_l4-gapfree-multi-4km_P1D_202611/timeChunked.zarr` — `CHL [10684, 4320, 8640]`, chunks `[1,512,1024]`, `fill −999`, `units mg m-3`, tiempo en "days since 1900-01-01".
- MY 300 m mensual: `.../cmems_obs-oc_glo_bgc-plankton_my_l4-olci-300m_P1M_202611/timeChunked.zarr` — `[127, 32400, 64800]`, 2016-04 → 2026-10, Δ≈0,00555°.
- NRT: mismo patrón en `mdl-arco-time-044` y `..._NRT_009_102`; 4 km diario `[1170, 4320, 8640]` = 2023-10-01 → 2026-12-13; 300 m `[2, 32400, 64800]` = oct–nov 2026.
- Climatología: `cmems_obs-oc_glo_bgc-plankton_my_l4-multi-climatology-4km_P1D_202311`.
- Comau, abril 2021: 300 m → 81×81 px, 1.258 válidos, p50 8,50, máx 69,84 mg/m³, 15,7 % >20, 1,1 % >50. 4 km (2021-04-01) → 11×10 px, 16 válidos, máx 1,70.
- Planilla FAN SERNAPESCA: `https://www.sernapesca.cl/app/uploads/2018/03/planilla_seguimiento_contingencia_fan_v20260312.xlsx` (200 OK; 5 hojas; 1.354 centros; 83 ACS; umbrales con Res. Ex. 2198 y 6073 de 2018).
- Verificados: Mardones et al. 2021 (*STOTEN* 766, DOI 10.1016/j.scitotenv.2020.144383, abstract con US$800 M y "no correlation"); León-Muñoz et al. 2018 (10.1038/s41598-018-19461-4); Montes et al. 2018 (10.1016/j.hal.2018.05.004); SERNAPESCA 14-oct-2026 (917,79 t) y 20-abr-2021 (4.120 t = 95 %, ACS 17A); IFOP SIOM y boletines; ERA5 CDS.
- **No verificados:** decreto de emergencia preventiva 2026–2027; archivo vigente de concesiones SUBPESCA; mapa FAN IFOP; informes sanitarios SERNAPESCA 2025.
