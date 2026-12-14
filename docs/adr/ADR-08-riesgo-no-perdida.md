# ADR-08 — El índice alerta sobre riesgo, no estima pérdida

**Estado:** Aceptada · **Fecha:** 2026-12-14

## Contexto

El objetivo intuitivo del proyecto sería responder "¿cuánto voy a perder?". La evidencia dice que no se puede.

Mardones et al. (2021), sobre el evento de 2016 —la mayor mortalidad de peces cultivados registrada en el mundo—, concluye explícitamente que **no hay correlación entre la magnitud de la mortalidad y la abundancia de células algales, ni con la edad de los peces**. La mortalidad depende de la especie, la toxicidad, el comportamiento de los peces, la maniobra de la empresa, la oxigenación y el momento.

Además, los umbrales de SERNAPESCA son de **nocividad referencial** (cuándo declarar contingencia), no de mortalidad. En Comau 2021 el bloom llegó a ~70.000 cél/mL: **3.500 veces** el umbral de *Heterosigma*. La relación entre "supera el umbral" y "mueren peces" es débil y no monótona.

## Decisión

El índice produce un **nivel de riesgo de que ocurra un episodio FAN**, con tres niveles (Normal / Vigilancia / Alerta) y una explicación de qué variables contribuyeron.

**No** produce:
- toneladas esperadas,
- pérdida en dólares,
- probabilidad de mortalidad,
- clasificación de especie ni de toxicidad.

El catálogo de eventos guarda siempre **cuál definición** usa cada cifra (`definicion_toneladas`: retiradas / mortalidad estimada / biomasa afectada), porque "4.120 t retiradas" ≠ "4.337 t de pérdida".

## Consecuencias

- Se evita la promesa imposible, que es la forma más rápida de perder credibilidad ante alguien que conoce el sector.
- El valor está en la **anticipación de la vigilancia**, no en la cuantificación del daño: "refuerza muestreos esta semana", no "vas a perder X".
- El basis risk del trigger paramétrico queda estructuralmente explicado, no oculto.
- El equipo de comunicación tiene una frase clara que repetir: *el índice dice cuándo mirar, no cuánto dolerá*.
