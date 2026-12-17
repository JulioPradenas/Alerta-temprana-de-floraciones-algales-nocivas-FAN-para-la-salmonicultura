# Monitoreo semanal de floraciones algales nocivas (FAN) en la salmonicultura chilena

**Un monitor semanal/nowcast y un estudio de factibilidad abierto con resultado negativo para alerta temprana.**
Costo cero · datos 100 % abiertos · código reproducible.

[![CI](https://github.com/JulioPradenas/fan-salmonicultura-chile/actions/workflows/ci.yml/badge.svg)](https://github.com/JulioPradenas/fan-salmonicultura-chile/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/)
[![Release](https://img.shields.io/badge/release-v1.1.0-green)](https://github.com/JulioPradenas/fan-salmonicultura-chile/releases/tag/v1.1)

**Sitio público:** <https://juliopradenas.github.io/fan-salmonicultura-chile/> · **Registro prospectivo:** <https://juliopradenas.github.io/fan-salmonicultura-chile/reports/prospective/estado.md> · actualización semanal automática (GitHub Actions + Pages).

> **Estado (17-dic-2026, release v1.1.0):** S0–S6 cerrados; S8 cerrado en **v1.0.0** y consolidado en **v1.1.0** (video P1 con guion actualizado y grabación pendiente). **v1.1.0** incluye la capa operativa NRT, la automatización semanal, el registro prospectivo, el catálogo revisado, el C4 ampliado y la evaluación histórica ampliada; ver [cierre v1.1.0](reports/v1.1_entrega.md). El backtest as-of del índice v0 no cumplió el criterio pre-registrado de alerta temprana: **0/3 eventos evaluables con alerta a 7–14 días**. Tras el no-go, el proyecto pivota a **monitor semanal/nowcast** y **estudio de factibilidad con resultado negativo** (ADR-11). S5: catálogo ampliado a **10 eventos** y 49 fragmentos de 16 fuentes, **10/10 fichas revisadas** (`revision_humana=true`; revisión documental en `reports/eventos/revision_ampliacion.md`), con etiquetas in-situ en `reports/eventos/insitu_labels.csv`; extractor LLM evaluado con **F1 = 1,00** en 20 fragmentos. C4 ampliado a las ACS 10B, 12A, 17B, 22B y 31A/30A/30B (135 sitios nuevos) y evaluación histórica ampliada **pre-registrada y ejecutada** en `docs/protocolo_evaluacion_ampliada.md`: **0/6 eventos nuevos con alerta en la ventana primaria** (0/9 con los originales), resultado negativo que no reabre el no-go; ver `reports/evaluacion_ampliada/resultados.md`. S6: dashboard v1, boletín con hash del protocolo y script local `scripts/update_monitor_weekly.py`; el corte operativo usa CHL 4 km NRT (latencia medida 1,96 d, corte 2026-12-12) y muestra 7 anomalías fuertes en Magallanes; ver [operación NRT](reports/operacion_nrt.md). La actualización semanal está programada en GitHub Actions (`.github/workflows/monitor-weekly.yml`) y se publica en GitHub Pages. El seguimiento prospectivo 2026–27 está pre-registrado en `docs/protocolo_prospectivo.md`, con log semanal y reporte público; API E6.3 omitida (P2). S7 (pricing) queda exploratorio/recortado. Ver [informe técnico](reports/informe_tecnico.md), [decisión](reports/s4_decision.md), [protocolo de monitoreo](docs/protocolo_monitoreo.md), [dashboard](reports/dashboard/index.html), [informe de factibilidad](reports/backtest.md), [catálogo de eventos](reports/event_catalog.md), [evaluación ampliada](reports/evaluacion_ampliada/resultados.md), [entrega S6](reports/s6_entrega.md), [cierre S8](reports/s8_entrega.md), [cierre v1.1.0](reports/v1.1_entrega.md) y [changelog](CHANGELOG.md). Evidencias C1–C4 en `reports/spike/` y decisión inicial en `reports/memo_go_no_go.md` (tag `spike-go`). Lo que sigue documenta el diseño, los datos verificados y las mediciones; los resultados se publican con su evidencia reproducible, incluidos sus límites.

---

## El hallazgo que motiva el proyecto

Chile sufrió en 2016 la **mayor mortalidad de peces cultivados registrada en el mundo**: un bloom de *Pseudochattonella verruculosa* en el Seno de Reloncaví con pérdidas de **US$ 800 millones** ([Mardones et al. 2021, *STOTEN* 766](https://doi.org/10.1016/j.scitotenv.2020.144383)). En 2021, un bloom de *Heterosigma akashiwo* en Comau provocó el retiro de **más de 4.000 toneladas** de salmón. En octubre de 2026, Magallanes registró **917,79 t** de mortalidad asociada a FAN.

Existe monitoreo oficial (IFOP, SERNAPESCA) y existen satélites de color del océano. Entonces, ¿por qué no se vio venir?

**Porque el producto satelital diario no resuelve un fiordo.**

El producto de clorofila **diario** de Copernicus Marine tiene **4 km** de resolución. El de **300 m es mensual**. Los canales de Los Lagos miden entre 1 y 4 km de ancho: caben en un píxel, o en ninguno.

Medición propia sobre el recuadro de Comau (lat −42,75…−42,30 / lon −72,85…−72,40), durante el evento de abril de 2021:

| Producto | Fecha | Píxeles válidos | Señal máxima |
|---|---|---|---|
| MY diario **4 km** | 2021-04-01 | 16 de 110 | **1,70 mg/m³** |
| MY **300 m** mensual | abr-2021 | 1.258 de 6.561 (19 %) | **69,84 mg/m³** · 15,7 % >20 · 1,1 % >50 |

El valor in-situ publicado para el mismo evento es ~70 mg/L ([Pinto-Torres et al. 2022](https://doi.org/10.5281/zenodo.7032991)). **El producto de 300 m lo reproduce; el diario de 4 km no lo ve.**

Ese contraste —entre lo que la industria necesita saber y lo que el dato diario disponible puede mostrar— es el problema que este proyecto intenta atacar con honestidad sobre sus límites.

---

## Qué es y qué no es

**Es** un ejercicio de ingeniería de datos que:

- construye un **monitor semanal** de anomalías de CHL y su contexto en 21 centros C4 de Los Lagos y Magallanes;
- documenta un **backtest as-of** honesto y un **estudio de factibilidad** cuyo resultado para alerta temprana a 7–14 días fue negativo (0/3 eventos);
- mantiene un **catálogo de eventos trazable**, extraído con LLM pero con cita textual obligatoria y revisión humana;
- publica un dashboard y un boletín de **monitoreo/nowcast** con latencias explícitas, no un sistema de alerta temprana validado.

**No es** y no pretende ser:

- un sistema de alerta oficial, ni un reemplazo de IFOP o SERNAPESCA;
- un sistema de alerta temprana validada ni un pronóstico a 7–14 días;
- un clasificador de especies o de toxicidad por satélite;
- un producto de seguro, ni una estimación de pérdidas;
- un modelo predictivo con métricas de clasificación: **hay 3 eventos en 10 años**, no alcanza para eso.

---

## Diseño en una imagen

```
Copernicus Marine (zarr S3 anónimo)   CDS / ERA5   SERNAPESCA   SUBPESCA / IDE
  ├ CHL 300 m mensual  ← columna vertebral de fiordo
  ├ CHL 4 km diario    ← contexto regional y mesoescala
  ├ GLORYS12V1 + PHY   ← SST, salinidad, estratificación
  └ Climatología 4 km  ← baseline independiente
                  │
                  ▼   Dagster local · GitHub Actions (CI)
        DATA LAKE  raw/ → staging/ → marts/   (Parquet, 40–56°S / 66–78°O)
                  │
                  ▼   climatología → anomalía → índice → backtest as-of
                  │
                  ├── Gemini free tier: catálogo de eventos con citas
                  ▼
        Dashboard estático + boletín semanal (monitoreo/nowcast)
```

**Tres decisiones que definen el resto:**

1. **Fuente híbrida.** No existe L4 diario a 300 m, así que el producto es **semanal** en fiordos, no diario. Se prefiere un nowcast honesto a un pronóstico falso.
2. **Sin aprendizaje supervisado.** Con n = 3 se usan anomalías robustas (z sobre log-clorofila) y reglas transparentes. Isolation Forest solo como comparación.
3. **El monitor describe anomalías, no estima daño.** [Mardones et al. 2021](https://doi.org/10.1016/j.scitotenv.2020.144383) concluye explícitamente que **no hay correlación entre abundancia algal y magnitud de mortalidad**. Prometer "cuánto vas a perder" sería mentir.

---

## Fuentes de datos

Todas abiertas. Ninguna requiere pago.

| Fuente | Uso | Acceso |
|---|---|---|
| `OCEANCOLOUR_GLO_BGC_L4_MY_009_104` — CHL 300 m mensual | Columna vertebral de fiordo | zarr S3 anónimo |
| `OCEANCOLOUR_GLO_BGC_L4_MY_009_104` — CHL 4 km diario | Contexto regional | zarr S3 anónimo |
| `OCEANCOLOUR_GLO_BGC_L4_NRT_009_102` | Corte operativo del monitor 2026 en adelante | zarr S3 anónimo |
| Climatología diaria 4 km precomputada | Baseline independiente | zarr S3 anónimo |
| `GLOBAL_MULTIYEAR_PHY_001_030` (GLORYS12V1) | Física histórica | CMEMS (registro) |
| `GLOBAL_ANALYSISFORECAST_PHY_001_024` | Física operacional | CMEMS (registro) |
| ERA5 / ERA5T (CDS) y respaldo Open-Meteo ERA5 | Viento, radiación, lluvia, temperatura | CDS API / Open-Meteo API |
| Planilla FAN de SERNAPESCA | Umbrales oficiales + 1.354 centros con ACS | XLSX directo |
| SERNAPESCA, IFOP, SIOM | Catálogo de eventos y validación in-situ | Web / PDF |

**Latencia real medida** (14-dic-2026), que es la que el backtest *as-of* debe simular:

| Producto | Cobertura | Latencia |
|---|---|---|
| MY diario 4 km | 1997-09-06 → 2026-12-06 | ~8 días |
| NRT diario 4 km | 2023-10-01 → 2026-12-13 | ~2 días (1,96 medido) |
| MY 300 m mensual | 2016-04 → 2026-10 | ~2 meses |
| NRT 300 m mensual | solo 2 meses (oct–nov 2026) | — |

Consecuencia incómoda pero útil: **el NRT no puede validar 2016 ni 2021.** Sirve para el corte operativo de 2026 en adelante; no se usa para alerta temprana ni para el backtest histórico. El backtest se hace con MY, y por eso modela la latencia de MY (~8 días), no la de NRT. El monitor vivo usa NRT (latencia medida 1,96 días) y muestra un corte más reciente (2026-12-12) que el as-of MY (2026-12-06).

---

## Umbrales oficiales

SERNAPESCA publica límites referenciales de nocividad por especie, en cél/mL, con respaldo en las Res. Ex. N° 2198 y N° 6073 (2018):

| Especie | Límite | Mecanismo |
|---|---|---|
| *Heterosigma akashiwo* | >20 | Ictiotóxica |
| *Pseudochattonella* cf. *verruculosa* | >50 | Ictiotóxica |
| *Pseudochattonella* spp. | >10 | Ictiotóxica |
| *Karenia* spp. | >40 | Ictiotóxica |
| *Alexandrium catenella* | >300 | Ictiotóxica |
| *Chaetoceros convolutus* | >5 | Daño branquial |

**Ojo con la interpretación:** estos umbrales marcan cuándo **declarar contingencia**, no cuándo mueren peces. En Comau 2021 el bloom llegó a ~70.000 cél/mL, es decir **3.500 veces** el umbral de *Heterosigma*. El catálogo de este proyecto guarda siempre cuál de las dos definiciones usa cada cifra.

---

## Estructura del repositorio

Lo que existe en la release v1.1.0:

```
├── PLAN.md                      ✅ Plan completo (v2.1), con la evidencia verificada
├── CHANGELOG.md                 ✅ Historial de versiones v1.0.0 y v1.1.0
├── docs/
│   ├── protocolo_prospectivo.md ✅ Pre-registro del seguimiento prospectivo 2026–27
│   ├── backlog.md               ✅ 8 épicas, 38 tickets, ruta crítica y avance S1
│   ├── protocolo_spike.md       ✅ Criterios C1–C4 y checklist del spike (S0)
│   ├── protocolo_monitoreo.md   ✅ Protocolo vigente del monitor semanal (pivote S4)
│   ├── operacion_monitor.md     ✅ Runbook S6: comando semanal, datos y cron
│   ├── protocolo_piloto.md      🗄️ Borrador histórico de alerta temprana (no ejecutado)
│   ├── fuentes.md               ✅ Qué está verificado y qué no
│   ├── data_dictionary.md       ✅ Diccionario de tablas; dims y catálogo C4 implementados
│   └── adr/                     ✅ Decisiones de arquitectura (ADR-01…11)
├── reports/
│   ├── memo_go_no_go.md         ✅ Decisión S0: GO con restricciones (tag spike-go)
│   ├── s4_decision.md           ✅ Pivote S4: no-go de alerta temprana → monitor
│   ├── monitor_semanal.md       ✅ Boletín semanal con hash de protocolo
│   ├── dashboard/index.html     ✅ Dashboard v1 de monitoreo
│   ├── monitor_weekly_manifest.json ✅ Manifiesto S6 (protocolo + hashes)
│   ├── s6_entrega.md            ✅ S6: dashboard v1 y boletín automatizado
│   ├── informe_tecnico.md       ✅ Informe técnico v1.0.0 + adenda v1.1.0
│   ├── operacion_nrt.md         ✅ Corte operativo NRT 4 km y latencia medida
│   ├── prospective/             ✅ estado.md + eventos_oficiales.csv (log en release)
│   ├── s8_entrega.md            ✅ Cierre S8 y checklist de release
│   ├── v1.1_entrega.md          ✅ Cierre v1.1.0: alcance, evidencia y pendientes
│   ├── portafolio.md            ✅ 3 bullets verificables CV/LinkedIn
│   ├── guion_video_3min.md      🟡 Guion del video; grabación pendiente
│   ├── posts/                    ✅ 2 posts finales (borradores)
│   ├── event_catalog.md         ✅ S5: catálogo curado con citas y revisión humana
│   ├── llm_eval.md              ✅ Evaluación LLM: F1=1,00 en 20 fragmentos
│   ├── eventos/                 ✅ corpus.yaml + event_catalog.yaml + insitu_labels.csv + revisión
│   ├── evaluacion_ampliada/      ✅ evaluación ejecutada: resultados, tablas y manifiesto
│   └── spike/                   ✅ Evidencias C1–C4 y memo C4
├── src/fan_risk/
│   ├── anomaly.py               ✅ Anomalía robusta (mediana + MAD sobre log-clorofila)
│   ├── eval/                     ✅ Features as-of y métricas del backtest (S4)
│   ├── features/                ✅ Climatología, anomalía por sitio y series CHL (E3.1/E2.6)
│   ├── features/physical.py     ✅ Física GLORYS/PHY 0–20 m y estratificación (E3.2)
│   ├── features/era5.py         ✅ ERA5 diaria por sitio y features atmosféricas (E3.2)
│   ├── index.py                 ✅ Índice v0 explicable con reglas YAML (E3.3)
│   ├── monitor.py               ✅ Clasificación del monitor semanal (pivote S4)
│   ├── dims.py                  ✅ dim_centro / dim_acs (Parquet, 1.354 centros y 84 ACS)
│   └── ingest/                  ✅ centros, copernicus, sitios, ingesta, calidad, ERA5 Open-Meteo
├── scripts/                     ✅ ingesta, features, backtest as-of, monitor y update_monitor_weekly
├── reports/s2_ingesta.md        ✅ Ingesta CHL, física, ERA5 y calidad
├── reports/s3_senal.md          ✅ Señal CHL y anomalías iniciales (E3.1/E2.6)
├── reports/s3_indice.md         ✅ Índice v0 y avance de física (E3.3/E3.2)
├── reports/backtest.md          ✅ Backtest as-of y estudio de factibilidad (S4, resultado negativo)
├── config/index_v0.yaml         ✅ Pesos y umbrales versionados del índice
├── notebooks/s3_casos.ipynb     ✅ Figuras reproducibles de Comau 2021 y Reloncaví 2016 (E3.4/E3.5)
├── dagster_project/             ✅ Esqueleto Dagster con asset dummy
├── tests/                       ✅ Lógica pura + capa network/slow
└── .github/workflows/ci.yml     ✅ ruff + pytest (Python 3.11 / 3.12)
```

---

## Inicio rápido

```bash
git clone https://github.com/JulioPradenas/fan-salmonicultura-chile.git
cd fan-salmonicultura-chile

python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

pytest -q          # tests actuales
ruff check .       # lint
```

Opcional, con `uv` (más rápido):

```bash
uv venv && uv pip install -e ".[dev]"
```

### Acceso a los datos

Los zarr de Copernicus Marine son de **lectura anónima**: no hace falta cuenta para explorar.

```python
import xarray as xr

URL = (
    "https://s3.waw3-1.cloudferro.com/mdl-arco-time-043/arco/"
    "OCEANCOLOUR_GLO_BGC_L4_MY_009_104/"
    "cmems_obs-oc_glo_bgc-plankton_my_l4-olci-300m_P1M_202611/timeChunked.zarr"
)
ds = xr.open_zarr(URL, consolidated=True, storage_options={"anon": True})
ds["CHL"].sel(time="2021-04", method="nearest")
```

**No hardcodear el bucket ni la ruta.** MY vive en `mdl-arco-time-043`, el NRT en `mdl-arco-time-044`, y el nombre del producto termina en un identificador mensual que cambia. Se leen desde el `dataset.stac.json` de cada ítem.

---

## Hoja de ruta

| Semana | Fechas | Foco |
|---|---|---|
| S0 | 15–20 dic | Spike de viabilidad (C1–C4) · memo go/no-go · este repo |
| S1 | 21–27 dic | Centros y ACS · crosswalk · esqueleto de Dagster |
| S2 | 28 dic–3 ene | Ingesta completa y backfill 2016–2026 |
| S3 | 4–10 ene | Señal + casos Comau y Reloncaví · **lanzamiento público** |
| S4 | 11–17 ene | Backtest *as-of* · **protocolo pre-registrado publicado** |
| S5 | 18–24 ene | Catálogo de eventos con LLM |
| S6 | 25–31 ene | Dashboard v1 y boletín semanal |
| S7 | 1–7 feb | Nota de diseño paramétrico · validación Magallanes |
| S8 | 8–14 feb | Reporte técnico · release v1.0 |

**Puertas de decisión:** los datos (fin S1) y la señal (fin S4) pueden cerrar el proyecto. Si la señal no aparece, **se publica el resultado negativo** en lugar de forzar números.

---

## Cómo se evalúa

Con tres eventos no se reporta AUC ni accuracy. Se reporta:

- **Recall por evento:** ¿hubo alerta en la ACS afectada durante los 7–14 días previos?
- **Lead time:** días entre la primera alerta y la primera mortalidad reportada.
- **Carga de alertas:** qué porcentaje de sitio-semana quedó en vigilancia fuera de eventos.
- **Acierto espacial:** cuántas celdas en alerta contenían centros efectivamente afectados.
- **Baselines:** clorofila sola, variables individuales, azar.

Y todo backtest es **as-of**: en cada fecha simulada solo se usan datos con timestamp de disponibilidad anterior a esa fecha. Sin eso, el ejercicio se engaña a sí mismo.

---

## Límites conocidos

- **Cobertura parcial.** En fiordos, el 300 m mensual dejó ~19 % de píxeles válidos en Comau abr-2021. Cobertura insuficiente se reporta como **"sin dato"**, nunca como "riesgo bajo".
- **Producto semanal, no diario.** Es una consecuencia de la resolución disponible, no una elección.
- **3 eventos.** Sirven para describir y para razonar por casos, no para inferencia estadística.
- **Ninguna relación causal** entre magnitud algal y mortalidad, según Mardones et al. (2021).
- **El decreto de emergencia preventiva 2026-27** que circula en algunos resúmenes **no está verificado** y no se usa en este proyecto.

---

## Aviso

> Este es un ejercicio independiente de análisis de datos abiertos. **No es una alerta oficial ni reemplaza** a IFOP, SERNAPESCA ni a los programas de monitoreo de la industria. Los datos satelitales tienen latencia y cobertura parcial; la ausencia de alerta **no implica ausencia de riesgo**. No se identifica a empresas ni centros como "en riesgo". No constituye asesoría de ningún tipo.

---

## Referencias

- Mardones, J. I. *et al.* (2021). Disentangling the environmental processes responsible for the world's largest farmed fish-killing harmful algal bloom: Chile, 2016. *Science of the Total Environment*, 766, 144383. [doi:10.1016/j.scitotenv.2020.144383](https://doi.org/10.1016/j.scitotenv.2020.144383)
- León-Muñoz, J. *et al.* (2018). Hydroclimatic conditions trigger record harmful algal bloom in western Patagonia (summer 2016). *Scientific Reports*, 8, 1330. [doi:10.1038/s41598-018-19461-4](https://doi.org/10.1038/s41598-018-19461-4)
- Montes, R. M. *et al.* (2018). Quantifying harmful algal bloom thresholds for farmed salmon in southern Chile. *Harmful Algae*. [doi:10.1016/j.hal.2018.05.004](https://doi.org/10.1016/j.hal.2018.05.004)
- Armijo, J. *et al.* (2020). The 2016 red tide crisis in southern Chile: Possible influence of the mass oceanic dumping of dead salmons. *Marine Pollution Bulletin*. [doi:10.1016/j.marpolbul.2019.110603](https://doi.org/10.1016/j.marpolbul.2019.110603)
- Pinto-Torres, M. *et al.* (2022). An extraordinary 2021 *Heterosigma akashiwo* (Raphidophyte) bloom in Chile: large-scale farmed salmon mortality associated with unusual environmental conditions. Zenodo. [doi:10.5281/zenodo.7032991](https://doi.org/10.5281/zenodo.7032991)

---

## Licencia

Código bajo [MIT](LICENSE). Contenido y datos derivados bajo [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/).
