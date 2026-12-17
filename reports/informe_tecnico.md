# Monitor semanal de floraciones algales nocivas para la salmonicultura chilena

> **Nota de versión (17-dic-2026, v1.1.0):** el informe base v1.0.0 se conserva como registro histórico; la **adenda v1.1.0** al final actualiza el estado operativo (CHL 4 km NRT, automatización semanal, registro prospectivo), el catálogo revisado (10 eventos), el C4 ampliado (156 sitios) y la evaluación histórica ampliada (0/6 alertas). La versión citable vigente es **v1.1.0**; ver `reports/v1.1_entrega.md`.

**Informe técnico · versión 1.0.0 (base) + adenda v1.1.0 · 17-dic-2026**

**Autor:** Julio Pradenas · **Licencia:** MIT (código) / CC-BY-4.0 (contenido) · **Repositorio:** <https://github.com/JulioPradenas/fan-salmonicultura-chile>

> Este es un ejercicio independiente con datos abiertos. **No es una alerta oficial ni reemplaza a IFOP, SERNAPESCA ni el monitoreo in-situ de la industria.** El producto vigente es un monitor semanal/nowcast de condiciones observadas, no un sistema de alerta temprana validado. La ausencia de anomalía no implica ausencia de riesgo.

## Resumen ejecutivo

El proyecto evaluó si un índice abierto de anomalías de clorofila podía anticipar entre 7 y 14 días tres eventos de floración algal nociva (FAN) en Los Lagos y Magallanes: Reloncaví 2016, Comau 2021 y Magallanes 2026. El backtest as-of, pre-registrado y construido con información disponible en cada emisión, dio **0/3 eventos evaluables con alerta** en la ventana primaria. La carga de alertas fuera de eventos fue **91/8.388 sitio-semanas (1,08 %)**.

El resultado no se presentó como un éxito arreglado: se aceptó como **estudio de factibilidad con resultado negativo** y el producto se reencuadró como **monitor semanal/nowcast**, con estados descriptivos, latencias explícitas y frescura visible. El monitor vigente cubre **21 centros C4**; al corte 2026-12-14, 7 tienen anomalía moderada, 11 no tienen anomalía y 3 están sin dato.

También se construyó un **catálogo de eventos con citas verificables** (33 fragmentos de 10 fuentes, 3 eventos), con revisión humana, y se evaluó un extractor LLM con un golden set de 20 fragmentos: **F1 = 1,00** en taxón, fechas, región y toneladas, con **0 campos sin respaldo**. El catálogo y su evaluación son evidencia de método; no cambian la conclusión negativa del backtest.

**Conclusión:** con los datos, la regla y los tres eventos disponibles no se valida la alerta temprana a 7–14 días. El resultado justifica un monitor honesto y un estudio de factibilidad; no prueba que el problema FAN sea imposible de anticipar con otros datos, resoluciones o hipótesis.

## 1. Problema y alcance

La salmonicultura chilena opera en fiordos y canales con dinámicas de floración difíciles de observar. El evento de Reloncaví 2016 causó pérdidas estimadas en **US$ 800 M** y está asociado a *Pseudochattonella verruculosa*; en Comau 2021 se retiraron más de **4.000 t** de salmón y se informó *Heterosigma akashiwo*; en Magallanes 2026 se registraron **917,79 t** de peces muertos en centros de ACS 43A/43B. La pregunta operativa razonable es si una señal satelital abierta puede dar ventaja con anticipación suficiente.

El alcance del proyecto es acotado:

- 21 centros C4 (casos y controles) en Los Lagos y Magallanes.
- CHL 4 km diario como variable primaria; CHL 300 m mensual, ERA5, GLORYS12V1 y física operacional como contexto.
- Índice v0 con anomalía robusta y precursores; backtest as-of con climatología de años anteriores.
- Producto público: dashboard estático, boletín semanal, protocolo y catálogo de eventos trazable.

Fuera de alcance: alerta oficial, predicción de pérdidas, clasificación de especie o toxicidad por satélite, identificación de empresas/centros “en riesgo”, uso comercial, y cualquier validación prospectiva. El proyecto originalmente exploró un modo sombra de alerta temprana; tras el no-go de S4, ese protocolo quedó como borrador histórico no ejecutado.

## 2. Datos

| Fuente | Uso | Resolución / cadencia | Latencia modelada |
|---|---|---|---|
| Copernicus Marine CHL 4 km MY/NRT | Variable primaria del monitor y backtest | 4 km diario | ~8 días (MY); ~2 días (NRT, corte operativo) |
| Copernicus Marine CHL 300 m MY | Contexto retrospectivo de casos; no entra al barrido semanal | 300 m mensual | ~2 meses |
| ERA5 / ERA5T | Viento, radiación, lluvia, temperatura | 0,25° diario | 5 días |
| GLORYS12V1 / PHY ANFC | Física 0–20 m y estratificación | Modelo | 60 días asumidos (supuesto) |
| SUBPESCA / SERNAPESCA | Centros, ACS, noticias de eventos | — | — |

La resolución importa. Los canales de Los Lagos miden típicamente 1–4 km de ancho: el producto de 4 km puede contener un canal en un píxel o no verlo; el de 300 m mensual tiene mejor resolución espacial pero llega demasiado tarde para un barrido semanal. El backtest histórico usa MY para no confundir la latencia operativa con la de NRT; el NRT se usa para el corte operativo desde 2026 y no valida 2016 ni 2021.

Los datos procesados no se versionan por tamaño; el repositorio versiona scripts, protocolos, catálogo de sitios, resultados agregados y salidas del monitor. La descarga y la ingesta se documentan en `docs/fuentes.md` y `reports/s2_ingesta.md`.

## 3. Método

### 3.1 Anomalía y as-of

Para cada sitio y semana se calcula una anomalía robusta de `log10(CHL 4 km + 0,1)` contra una climatología de años anteriores (±15 días, mediana/MAD, piso 0,25). La ventana móvil de 7 días termina en el corte semanal. La emisión as-of usa solo observaciones cuyo `valid_time + latencia ≤ week_start`, de modo que el backtest no ve el futuro.

La tabla final tiene **12.012 sitio-semanas**: 21 sitios × 572 emisiones semanales entre 2016-01-04 y 2026-12-14. Para hacer evaluable Reloncaví 2016 se ingirió historia CHL 4 km 2011–2015 (38.346 filas diarias); sin esa historia, 2016 no tendría climatología previa.

### 3.2 Índice v0

El índice usa `z_chl` y cuatro precursores atmosféricos/físicos versionados en `config/index_v0.yaml`:

- `alerta`: `z_chl ≥ 2` sostenido dos semanas consecutivas.
- `vigilancia`: `z_chl ≥ 1` o al menos dos precursores fuertes (`wind_z ≤ −1`, `ssrd_z ≥ 1`, `tp7d_z ≤ −1`, `stratification_z ≥ 1`).
- `normal`: sin señal ni precursores.
- `sin_dato`: cobertura < 0,15 o ausencia de `z_chl`.

Los umbrales no se ajustaron después de ver el backtest. El monitor posterior usa estados descriptivos —`sin_dato`, `sin_anomalia`, `anomalia_moderada`, `anomalia_fuerte`, `anomalia_fuerte_sostenida`— y no la etiqueta `alerta`.

### 3.3 Evaluación de eventos

La ventana primaria es una alerta entre **7 y 14 días antes** de la fecha del evento. Se registran casos y controles, emisiones evaluables, alertas, lead time y alertas previas de 30 días. La conclusión de factibilidad no depende de una única fecha para 2016: los papers sitúan Reloncaví en el verano austral (febrero–marzo), y el backtest se actualizó a una referencia `2016-03-01` con `date_exact=false`. Con esa referencia, la emisión de la ventana es 2016-02-22 (lead 8 días). Comau se referencia al 2021-04-02 y Magallanes al 2026-10-09.

### 3.4 Catálogo y evaluación LLM

El catálogo S5 se construyó con un corpus de **33 fragmentos de 10 fuentes primarias** (SERNAPESCA, Mardones et al. 2021, León-Muñoz et al. 2018) y un esquema Pydantic que exige cita literal para cada campo con valor. Se evaluó un extractor Gemini 3.5 Flash Lite sobre un golden set de **20 fragmentos** con etiquetas manuales para `taxon`, `fecha_inicio`, `fecha_fin`, `region` y `toneladas`. El catálogo final tiene revisión humana confirmada el 16-dic-2026 (`revision_humana=true`).

## 4. Resultados

### 4.1 Backtest as-of

| Evento | Fecha de referencia | Emisiones en ventana | Evaluable | Casos evaluables | Alerta 7–14 d | Lead |
|---|---:|---:|---|---:|---|---|
| Reloncaví 2016 | 2016-03-01 | 1 | sí | 3 | no | — |
| Comau 2021 | 2021-04-02 | 1 | sí | 3 | no | — |
| Magallanes 2026 | 2026-10-09 | 1 | sí | 7 | no | — |

**0/3 eventos** con alerta en la ventana. El baseline “solo clorofila” también da 0/3 porque la alerta v0 depende de `z_chl`; los precursores solo cambian `vigilancia`. La carga de alertas fuera de eventos fue **91/8.388 = 1,08 %**. La regla “señal” (vigilancia o alerta) dio **1/3 eventos** con una tasa fuera de eventos de **13,42 %** (índice) frente a **10,32 %** (CHL sola); la tabla completa de reglas, sensibilidad y eventos está en `reports/backtest_asof_*.csv`.

El detalle por evento:

- **Reloncaví 2016:** en la emisión 2016-02-22 los 3 casos tienen `z_chl` entre 0,22 y 0,40, sin alerta ni vigilancia. El máximo `z_chl` en casos de enero–marzo fue 1,99 (2016-01-11); el primer `z≥2` aparece en mayo–junio, después del evento. La corrección de fecha desde la referencia previa de abril no cambió la conclusión.
- **Comau 2021:** 5 casos en la ventana, 3 con dato evaluable; sin alerta. 
- **Magallanes 2026:** `z_chl` de 2,18–3,75 a 11 días, pero la regla exigía persistencia de 2 semanas y quedó en `vigilancia`; la alerta se emitió 4 días antes del evento, fuera de la ventana primaria. Es una limitación de la regla, no un problema de datos.

### 4.2 Monitor vigente

Al corte **2026-12-14** (CHL 4 km hasta 2026-12-06; ERA5 y física hasta 2026-10-31):

| Estado descriptivo | Centros |
|---|---:|
| Anomalía moderada | 7 |
| Sin anomalía | 11 |
| Sin dato | 3 |
| Anomalía fuerte / sostenida | 0 |

Los 7 centros con anomalía moderada corresponden a casos de Magallanes 2026. El monitor no usa la palabra `alerta` para sus categorías y muestra las ventanas de cada fuente; `sin_dato` no es “sin riesgo”.

### 4.3 Catálogo y extractor

El catálogo tiene 3 eventos, 33 fragmentos y 10 fuentes; los campos nulos quedan nulos cuando la fuente no los informa. La evaluación LLM dio F1 = 1,00 en los cinco campos, 0 fallos y 0 campos sin respaldo en la corrida final. El golden set conserva etiquetas manuales del asistente; la revisión humana confirmada aplica al catálogo de eventos, no a una revisión independiente de cada etiqueta del golden set.

### 4.4 Producto

El dashboard v1 incluye mapa de centros, resumen por ACS, búsqueda semanal, fichas de evento, metodología, límites y disclaimer. El boletín se genera con el mismo build e incluye hash SHA-256 del protocolo y fecha de generación. `scripts/update_monitor_weekly.py` valida los artefactos y escribe un manifiesto con sus hashes. La generación es local; no descarga datos por sí sola y no se configuró un scheduler ni publicación externa. La API E6.3 se omitió por prioridad P2.

## 5. Límites y validez

- **Tres eventos no permiten estimar precisión ni generalizar.** El backtest es histórico, no prospectivo; `date_exact=false` para 2016 y fechas de Comau/Magallanes tomadas de fuentes oficiales.
- **Fechas y fuente de 2016:** Mardones (2021) y León-Muñoz (2018) sitúan el evento en febrero–marzo; la etiqueta histórica “abril-2016” de C2/C4/S3 se conserva con nota. La región y ACS 2 de Reloncaví se apoyan en notas posteriores de SERNAPESCA; los centros no se individualizan en las fuentes del corpus.
- **Resolución y latencia:** 4 km diario no resuelve fiordos; 300 m mensual no está en el barrido semanal por latencia; CHL MY tiene ~8 días; ERA5 tiene 5 días; la latencia de 60 días de la física es un supuesto no medido.
- **Huecos:** no se imputan; `sin_dato` y la falta de historia de ERA5/física en 2016 limitan los precursores a dos eventos (`precursor_*` evaluado con 2 eventos). La cobertura CHL es parcial.
- **Controles:** se definen como centros de una ACS vecina no mencionados por la fuente; es ausencia de reporte, no prueba negativa.
- **No hay verdad in-situ ni especies/toxicidad:** el monitor no identifica toxicidad, especie ni pérdida esperada; no se compara con un observatorio de células o toxinas.
- **Catálogo:** la evaluación LLM se hizo por fragmento y con etiquetas manuales; no es una evaluación de extracción de eventos completos ni una revisión humana del golden set. El catálogo de eventos es una curaduría manual.
- **Producto:** no hay scheduler/publicación externa; si los datos no se actualizan, el monitor repite el corte anterior. No es alerta oficial ni pronóstico.
- **S7 pricing:** no se desarrolló una nota paramétrica comercial porque no hay señal validada que justifique un trigger. Cualquier diseño de seguro requeriría otra hipótesis, datos de pérdidas y una discusión explícita de basis risk; Mardones et al. (2021) reportan ausencia de correlación entre magnitud de mortalidad y abundancia celular, lo que refuerza la cautela.

## 6. Lecciones

1. **Un resultado negativo bien medido es un resultado.** El criterio pre-registrado falló; ajustar umbrales después habría sido overfitting narrativo. El pivote a monitor conserva el valor de los datos y hace visible lo que sí se puede afirmar.
2. **As-of es una decisión de producto, no un detalle técnico.** La latencia cambia qué pregunta se puede responder. Un monitor honesto es más útil que una alerta con fecha incorrecta.
3. **La fecha del evento es parte del método.** El catálogo de fuentes mostró que Reloncaví 2016 se sitúa en febrero–marzo; corregir la referencia no cambió el no-go, pero mostró que las etiquetas históricas deben auditarse.
4. **La trazabilidad de citas escala mejor que la confianza ciega.** El catálogo exige cita literal por campo; la evaluación LLM obliga a citar o devolver `null`. Esa disciplina deja claro qué es dato y qué es interpretación.
5. **El producto debe decir qué no es.** “Monitor semanal” no es un eufemismo de “alerta fallida”: es un producto distinto, con cadencia, frescura y límites. El lenguaje importa tanto como el backtest.

## 7. Reproducibilidad

```bash
git clone https://github.com/JulioPradenas/fan-salmonicultura-chile.git
cd fan-salmonicultura-chile
python -m venv .venv
.venv/bin/python -m pip install -e ".[dev,sci]"
PYTHONPATH=src .venv/bin/python -m pytest -q -m 'not network'
PYTHONPATH=src .venv/bin/python scripts/build_monitor_dashboard.py
PYTHONPATH=src .venv/bin/python scripts/update_monitor_weekly.py
```

El backtest as-of se regenera con:

```bash
PYTHONPATH=src .venv/bin/python scripts/backtest_asof.py \
  --chl-history data/processed/fact_site_day_4km_2011_2015.parquet
```

La evaluación LLM requiere `GEMINI_API_KEY` y se ejecuta con:

```bash
PYTHONPATH=src .venv/bin/python scripts/evaluate_llm.py
```

Las salidas de datos y el catálogo están descritos en `docs/data_dictionary.md`; el protocolo, en `docs/protocolo_monitoreo.md`; el runbook semanal, en `docs/operacion_monitor.md`. El repositorio no versiona los datos grandes; las rutas y fuentes se documentan en `docs/fuentes.md` y `reports/s2_ingesta.md`.

## Adenda v1.1.0 — estado vigente (17-dic-2026)

La v1.1.0 consolida en una sola versión citable el trabajo posterior a v1.0.0. El resultado central no cambia: **el índice v0 no valida alerta temprana**; el producto vigente es un monitor semanal/nowcast y el estudio se reporta con resultado negativo. No se cambiaron umbrales, persistencia ni la regla después de ver resultados.

### Operación, automatización y prospectivo

- El corte operativo usa **CHL 4 km NRT** (latencia medida **1,96 días**; cutoff 2026-12-12) con MY como respaldo y para el backtest. Corte 2026-12-14: **7 centros con anomalía fuerte** (todos en Magallanes; z NRT 2,66–3,48), **11 sin anomalía** y **3 sin dato**. `anomalia_fuerte` no es alerta ni pronóstico.
- `.github/workflows/monitor-weekly.yml` corre los lunes 12:30 UTC: refresca 28 días de NRT, falla si la frescura es >7 días, ejecuta tests, registra la emisión prospectiva y publica dashboard/reportes en GitHub Pages. El script local `scripts/update_monitor_weekly.py` sigue disponible.
- El **registro prospectivo 2026–27** está pre-registrado (`docs/protocolo_prospectivo.md`): nowcast concurrente, log por sitio/emisión en el release `monitor-data-v1`, primera emisión **2026-12-21**, cierre tentativo **2027-05-31**. A la fecha no hay emisiones prospectivas registradas.

### Catálogo revisado, C4 ampliado y evaluación histórica

- **Catálogo S5:** 10 eventos, **49 fragmentos de 16 fuentes**; las 7 fichas nuevas se revisaron contra notas oficiales de SERNAPESCA y quedan **10/10 con `revision_humana=true`** (`reports/eventos/revision_ampliacion.md`). Se corrigieron dos grafías de taxón en el campo normalizado y se conservó la cita textual. La evaluación LLM (F1 = 1,00) sigue siendo la de los 20 fragmentos originales.
- **C4 ampliado:** 135 sitios nuevos (115 casos, 20 controles) en ACS 10B, 12A, 17B, 22B y 31A/30A/30B para 5 eventos; los 21 sitios originales se conservan (156 en total). `reloncavi_2023` reutiliza los 5 sitios de ACS 2. Detalle en `reports/spike/C4_ampliado.md`.
- **Evaluación ampliada pre-registrada** (`docs/protocolo_evaluacion_ampliada.md`, SHA-256 `ad0bafec33d72c81cc37ea0d5eaa318d83bc2b61e7feb0c9bd1fb064d6944a9c`) y ejecutada en **156 sitios × 572 emisiones semanales**:
  - Cohorte primaria: **0/6 eventos nuevos con alerta en la ventana 7–14 d** (6/6 evaluables; 109 sitio-semanas de caso evaluables); máximo `z_chl` = 1,63 (Aysén 2022), sin alcanzar `z ≥ 2`.
  - Cohorte secundaria: 0/3 originales; total 0/9. Magallanes 2026 pasa a `alerta` 4 días antes (fuera de la ventana), consistente con S4.
  - Carga de `alerta`: 210/66.622 = **0,32 %** en el C4 ampliado (156 sitios); 119/58.250 = 0,20 % en los 135 sitios nuevos; 91/8.372 = 1,09 % en el C4 original con la exclusión ampliada.
  - Sensibilidad: solo `z ≥ 1,5` con persistencia 1 alerta 1/6 (carga 4,55 %); las combinaciones con `z ≥ 2` dan 0/6. No se adopta ninguna regla nueva.
  - **No se cumple** el criterio pre-registrado ≥2/6. Es un resultado negativo de replicación histórica; no reabre el no-go ni es validación prospectiva.
- Límites: solo 2 de 6 eventos nuevos tienen fecha de inicio explícita; los otros usan fecha de reporte; solo se evaluó la regla CHL primaria (no se extendieron ERA5/GLORYS ni precursores); los casos son réplicas de la ACS afectada; controles de conveniencia.

### Cierre

- Versión `1.1.0` en `pyproject.toml`, `CITATION.cff` y `fan_risk.__version__`; tag y release `v1.1`. Cierre: `reports/v1.1_entrega.md`.
- **E8.3 (P1) sigue pendiente de grabación del autor**; el guion está actualizado a v1.1.0 y no se incluye video sintético. S7 (pricing) queda exploratorio/recortado; E6.3 API omitida (P2).

## 8. Referencias

- Mardones, J. I. et al. (2021). *Disentangling the environmental processes responsible for the world's largest farmed fish-killing harmful algal bloom: Chile, 2016.* Science of the Total Environment 766:144383. [doi:10.1016/j.scitotenv.2020.144383](https://doi.org/10.1016/j.scitotenv.2020.144383)
- León-Muñoz, J., Urbina, M. A., Garreaud, R., & Iriarte, J. L. (2018). *Hydroclimatic conditions trigger record harmful algal bloom in western Patagonia (summer 2016).* Scientific Reports 8:1330. [doi:10.1038/s41598-018-19461-4](https://doi.org/10.1038/s41598-018-19461-4)
- SERNAPESCA. Noticias de eventos Comau 2021 y Magallanes 2026; URLs y citas en `reports/eventos/corpus.yaml`.
- Plataforma Copernicus Marine Service (CHL 4 km/300 m, GLORYS12V1, PHY), ERA5/ERA5T y SUBPESCA (concesiones). Detalle y fechas de consulta en `docs/fuentes.md`.
