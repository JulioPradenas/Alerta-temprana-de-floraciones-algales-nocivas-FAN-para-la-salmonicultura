# Protocolo de seguimiento prospectivo del Monitor semanal FAN 2026–27

**Versión:** 1.0 · **Fecha de pre-registro:** 16-dic-2026 · **Estado:** pre-registrado antes de la primera emisión prospectiva

> Este protocolo evalúa el monitor como **nowcast concurrente**. No evalúa alerta temprana a 7–14 días, no cambia los umbrales del índice v0 y no afirma que las categorías sean una alerta oficial. La primera emisión incluida será la del **lunes 2026-12-21**. La emisión 2026-12-14 y anteriores son línea base y no se cuentan en el registro prospectivo.

## 1. Objetivo y alcance

Registrar cada emisión semanal del monitor y describir su desempeño como nowcast durante la temporada 2026–27, usando desenlaces oficiales cuando existan. El periodo de registro es **2026-12-21 → 2027-05-31** (fecha de cierre tentativa; cualquier extensión se reporta como enmienda versionada).

Unidades: los **21 centros C4** y las ACS que contienen al menos un centro C4 (2, 3A, 16, 17A, 43A, 43B y 44). No se generaliza a todos los centros de la salmonicultura chilena.

## 2. Datos y registro

- **Log semanal:** una fila por sitio por emisión, con `emision`, `cutoff_chl_4km`, `site_key`,
  `evento`, `rol`, `acs`, `estado`, `z_chl`, `coverage_frac`, `persistencia_chl`,
  `source_chl`, `protocol_sha256` y `recorded_at`. Se guarda como
  `prospective-log-2026-27.csv` en el release de datos `monitor-data-v1` y se publica en Pages.
- **No se imputan huecos:** `sin_dato` es un estado observado, no un cero.
- **Etiquetas de desenlace:** `reports/prospective/eventos_oficiales.csv`, completado por el
  autor con reportes de SERNAPESCA/IFOP/prensa oficial; cada fila debe incluir URL, fecha,
  ACS afectada y cita. Una ACS sin reporte **no equivale a ausencia de evento**.
- Las métricas se calculan con `scripts/render_prospective_report.py`; cualquier corrección
  de datos se documenta con fecha y motivo.

## 3. Métricas primarias (pre-registradas)

1. **Cobertura y frescura.** Proporción de sitio-semanas con `z_chl` válido sobre el total;
   edad del cutoff NRT respecto de la emisión (días); número de sitios con dato por emisión.
2. **Distribución y estabilidad de estados.** Proporción de sitio-semanas en cada estado;
   número de transiciones de estado por sitio; duración de las rachas de
   `anomalia_fuerte`/`anomalia_fuerte_sostenida`. Se reportan conteos y denominadores.
3. **Sensibilidad concurrente ante eventos oficiales.** Para cada evento oficial cuyo primer
   reporte ocurra dentro del periodo y afecte a una ACS C4: se toma la **última emisión con
   `week_start ≤ fecha del evento`** (sin lookahead) y se considera señal si al menos un sitio
   de la ACS tiene `anomalia_fuerte` o `anomalia_fuerte_sostenida` en esa emisión. Es
   sensibilidad concurrente, no alerta temprana. Se reporta también la definición amplia
   (`anomalia_moderada` o mayor) como métrica secundaria.
4. **Tasa de señales en ACS-semanas sin reporte oficial (proxy de falsos positivos).**
   Por ACS-semana del periodo sin evento oficial reportado en ±7 días, proporción con al
   menos un sitio en `anomalia_fuerte`/`anomalia_fuerte_sostenida` en la última emisión
   ≤ el lunes de esa semana. Es un proxy: un reporte ausente no es prueba negativa.
5. **Desfase temporal descriptivo.** Días entre la última emisión con señal y la fecha del
   evento oficial, por evento. No se usa para afirmar anticipación ni alerta temprana.

No se pre-registran pruebas de significación ni comparaciones de modelos. El tamaño esperado
de eventos es pequeño; el reporte final será descriptivo con numeradores y denominadores
explícitos. Un periodo sin eventos se reporta como tal.

## 4. Reglas de análisis y enmiendas

- No se ajustan umbrales, persistencia ni estados después de ver el periodo prospectivo.
- Una nueva regla (v2) sería una hipótesis distinta y requeriría su propio pre-registro.
- Enmiendas solo versionadas y fechadas, antes de analizar el desenlace que motivaría el
  cambio; se incluye el hash del protocolo en cada fila del log.
- Se reportan tanto los eventos con señal como los que no; no se excluyen eventos por
  ocurrir cerca de feriados, vacaciones o falta de datos.
- Cierre tentativo: 2027-05-31. Reporte final tentativo: 2027-06-30.

## 5. Limitaciones declaradas de antemano

- El monitor tiene solo 21 centros y 7 ACS; la cobertura de la industria es parcial.
- NRT 4 km no resuelve fiordos; la física tiene latencia supuesta y ERA5/física pueden estar
  más atrasados que CHL.
- No hay verdad in-situ ni toxicidad en el flujo automático; los desenlaces dependen de
  reportes oficiales, que pueden ser tardíos, incompletos o no individualizar centros.
- El registro no valida 2016 ni 2021 y no convierte el monitor en alerta temprana.
- El corte NRT de 2026-12-14 es línea base; no se usa para calcular métricas prospectivas.

## 6. Trazabilidad

- Protocolo: este archivo. Su SHA-256 se incluye en el log y en el reporte.
- Log: release de datos `monitor-data-v1`, archivo `prospective-log-2026-27.csv`.
- Reporte público: `reports/prospective/estado.md` y
  <https://juliopradenas.github.io/fan-salmonicultura-chile/reports/prospective/estado.md>.
- Automatización: `.github/workflows/monitor-weekly.yml` (lunes 12:30 UTC).
