# ADR-10 — Costo cero, sin servicios always-on

**Estado:** Aceptada · **Fecha:** 2026-12-14

## Contexto

El proyecto se construye en 8 semanas a tiempo completo, en paralelo con búsqueda de empleo. El recurso escaso es el **tiempo**, no el dinero. Un gasto mensual crearía una obligación de mantener el proyecto vivo después del cierre, y un servicio always-on crearía una obligación operacional incompatible con un piloto.

## Decisión

El stack completo corre en **US$ 0**:

| Componente | Elección | Costo |
|---|---|---|
| Datos satelitales | Copernicus Marine zarr anónimo | 0 |
| Reanálisis climático | ERA5 vía CDS | 0 |
| Orquestación | Dagster local | 0 |
| Catálogo LLM | Gemini free tier | 0 |
| Dashboard | Streamlit Community Cloud | 0 |
| CI | GitHub Actions (repos públicos) | 0 |
| Almacenamiento | Disco local + repo | 0 |

**Nada de servicios always-on.** El boletín semanal corre por GitHub Actions programado, no por un servidor.

## Consecuencias

- El proyecto se puede abandonar sin costo hundido. Eso es una virtud, no un defecto: el piloto termina en febrero y el artefacto queda.
- Los límites del free tier condicionan el diseño: Gemini con cuotas, Streamlit con sleep tras inactividad. Se documenta en el README.
- Si el proyecto se profesionaliza, el primer gasto sería un lugar donde correr el pipeline de forma confiable; eso se decide con un ADR nuevo y con un cliente, no antes.
