# ADR-01 — Fuente híbrida de color del océano

**Estado:** Aceptada · **Fecha:** 2026-12-14

## Contexto

El proyecto necesita resolución espacial para fiordos (1–4 km de ancho) y resolución temporal para alertar con días de anticipación. Copernicus Marine no ofrece ambas cosas en un solo producto:

- El L4 de **4 km** es **diario**, con serie larga desde 1997.
- El L4 de **300 m** es **mensual**, con serie desde 2016.

Medición sobre Comau en abril de 2021: el 4 km da un máximo de **1,70 mg/m³** con 16 píxeles válidos; el 300 m da **69,84 mg/m³** con 1.258 válidos. El valor in-situ publicado es ~70 mg/L. El 4 km no ve el evento.

## Decisión

Usar una **arquitectura híbrida**:

1. **300 m mensual** como columna vertebral de fiordo: define si hubo anomalía en el mes.
2. **4 km diario** como contexto regional y mesoescala: informa la fase y la extensión, no el valor puntual del fiordo.
3. **Física a 1/12°** (GLORYS12V1) y **ERA5** como condicionantes: estratificación, viento, radiación, lluvia.
4. **Sentinel-3 OLCI crudo: fuera del MVP.** Procesarlo exige `snap`/`pySNAP` o cadenas propias de corrección atmosférica; el costo en tiempo no cabe en 8 semanas.

## Consecuencias

- El producto es **semanal**, no diario. Es una consecuencia de la resolución, no una elección estética.
- La cobertura parcial debe reportarse como **"sin dato"**, nunca como "riesgo bajo".
- El dashboard debe mostrar la diferencia de resolución de forma visible: es el hallazgo que justifica el proyecto.
- Si en el futuro se necesita diario a 300 m, la vía es OLCI crudo o un cubo armonizado; se reevalúa con un ADR nuevo.
