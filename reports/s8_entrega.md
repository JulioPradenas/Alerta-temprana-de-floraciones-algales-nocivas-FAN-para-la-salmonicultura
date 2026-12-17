# S8 — Cierre, reporte y release v1.0

> **Nota (17-dic-2026, v1.1.0):** este memo documenta el cierre original en v1.0.0. El estado vigente se consolida en **v1.1.0**; ver `reports/v1.1_entrega.md`. El pendiente E8.3 (video P1) sigue igual.

**Fecha:** 16-dic-2026 · **Versión:** 1.0.0

## Estado por ticket

| Ticket | Estado | Entregable |
|---|---|---|
| E8.1 Tests y docs | ✅ | `pytest` verde; README, data dictionary y runbook actualizados; informe y posts enlazados. |
| E8.2 Reporte técnico | ✅ | `reports/informe_tecnico.md` (informe v1.0.0, método, resultados, límites y lecciones). |
| E8.3 Video 3 min | 🟡 | `reports/guion_video_3min.md`; grabación pendiente por el autor. No se simula video. |
| E8.4 2 posts finales | ✅ | `reports/posts/post_1_tecnico.md` y `reports/posts/post_2_lecciones.md` (borradores listos para publicar). |
| E8.5 Bullets CV/LinkedIn | ✅ | `reports/portafolio.md` con 3 bullets verificables. |
| E8.6 Release v1.0 | ✅ | `CHANGELOG.md`, versión 1.0.0 en `pyproject.toml`/`CITATION.cff`, tag `v1.0` y release de GitHub. |

## Cierre de alcance

- **S4:** hipótesis de alerta temprana no validada (0/3 alertas en 7–14 días); producto pivoteado a monitor semanal/nowcast y estudio de factibilidad con resultado negativo.
- **S5:** catálogo de eventos trazable, con revisión humana y evaluación LLM.
- **S6:** dashboard v1 y automatización local del boletín, con hash del protocolo y manifiesto.
- **S7:** pricing paramétrico queda exploratorio/recortado. No hay señal validada que justifique un trigger comercial; una nota sería especulativa y requiere datos de pérdidas y análisis de basis risk.
- **S8:** cerrado con excepción del video P1 (guion listo; grabación pendiente).

## Cómo verificar

```bash
PYTHONPATH=src /tmp/fantest/bin/python -m pytest -q -m 'not network'
PYTHONPATH=src .venv/bin/python scripts/update_monitor_weekly.py
```

El dashboard local es `reports/dashboard/index.html`; el boletín, `reports/monitor_semanal.md`.
La release no debe leerse como validación prospectiva ni como alerta operacional.

## Enlaces

- Release: <https://github.com/JulioPradenas/fan-salmonicultura-chile/releases/tag/v1.0>
- Repo: <https://github.com/JulioPradenas/fan-salmonicultura-chile>
- Informe: `reports/informe_tecnico.md`
- Factibilidad: `reports/backtest.md`
- Catálogo: `reports/event_catalog.md`
- Monitor: `docs/protocolo_monitoreo.md`
