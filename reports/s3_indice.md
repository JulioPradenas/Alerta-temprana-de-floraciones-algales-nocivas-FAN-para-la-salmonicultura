# S3 — Índice v0 y avance de física (E3.3/E3.2)

**Fecha:** 15-dic-2026 · **Estado:** E3.3 esqueleto implementado y testeado; E3.2 extracción física de superficie con GLORYS/PHY completo; ERA5 sigue pendiente para la parte atmosférica.

## E3.3 — índice de riesgo v0

Configuración versionada: `config/index_v0.yaml`. Reglas:

- `alerta`: `z_chl ≥ 2` durante **2 semanas consecutivas** y cobertura ≥ 0,15.
- `vigilancia`: `z_chl ≥ 1` **o** al menos **2 precursores fuertes**.
- `normal`: sin señal ni precursores.
- `sin_dato`: cobertura insuficiente, `z_chl` ausente o línea base incompleta. No se convierte en `normal` por defecto.

Precursores (peso 0,25 cada uno):

| Variable | Dirección | Umbral |
|---|---|---:|
| `wind_z` (viento) | baja | ≤ -1 |
| `ssrd_z` (radiación) | alta | ≥ 1 |
| `tp7d_z` (lluvia 7 d) | baja | ≤ -1 |
| `stratification_z` | alta | ≥ 1 |

`src/fan_risk/index.py` calcula persistencia por sitio (semanas exactamente a 7 días), el nivel, el score de precursores y una explicación JSON por fila con valor, umbral, peso, contribución y disponibilidad de cada variable. Si falta un precursor, queda `disponible=false`; no se asume riesgo bajo. Pruebas: `tests/test_index.py` (niveles, persistencia, cobertura, precursores, explicación).

**Corrida preliminar:** se generó `fact_ambient_site_week.parquet` (11.991 filas) con CHL 4 km/300 m y física GLORYS; ERA5 y estratificación quedan `NaN`. Sobre esa tabla parcial, `risk_site_week.parquet` dio 8.482 `normal`, 1.519 `vigilancia`, 213 `alerta` y 1.777 `sin_dato`. Es una corrida de integración, **no** el índice final: sin `wind`, `ssrd`, `tp7d` ni estratificación, los 213 alertas son casi todas de Magallanes 2026 y dependen solo de la anomalía CHL. Cuando lleguen ERA5 y 20 m hay que regenerar ambas tablas.

## E3.2 — extracción física inicial

Script: `scripts/build_physical.py`; módulo: `src/fan_risk/features/physical.py`.

- GLORYS/PHY tienen ~0,083° (~9 km); muchos centros C4 están en fiordos y el píxel del centro es tierra. Se usa el **píxel oceánico válido más cercano dentro de 0,5°** y se guarda `physics_distance_deg`; no se imputa.
- Tras completar GLORYS (130 meses) y PHY (24 meses): **83.097 filas sitio-día** (GLORYS 2016-01→2026-10), 90,5 % con física; 19 de 21 sitios con píxel dentro de 0,5°. Los controles de Magallanes 120008 y 120054 quedan a ~0,78° y sin física; se reportan como faltantes.
- Variables extraídas: `sst`, `sal`, `mld` (MLD), `uo`, `vo`, velocidad de corriente; `source` GLORYS/PHY.
- **Limitación:** la ingesta física actual descarga solo 0,5 m; la **estratificación ΔT 0–20 m** sigue pendiente. GLORYS/PHY de superficie ya están completos.
- **Limitación:** la física a 0,083° no resuelve varios fiordos; incluso con el píxel más cercano, la representatividad local es limitada. Debe quedar explícito en el dashboard y en el informe.

## Qué falta para cerrar E3.2

1. Completar 20 m/estratificación (backfill de superficie GLORYS/PHY ya terminó).
2. Cuando llegue ERA5 (`daily_sum`), calcular `wind`, `ssrd`, `tp7d` y sus z; unir en `fact_ambient_site_week`.
3. Regenerar `risk_site_week` con precursores completos; la corrida actual sin ERA5/estratificación no es la versión final.
4. Revisar cobertura/representatividad física de los sitios de Magallanes.

`ERA5` no bloquea los pasos 1–3 de CHL/física; solo aporta `wind`, `ssrd` y `tp7d` cuando termine la cola de CDS.
