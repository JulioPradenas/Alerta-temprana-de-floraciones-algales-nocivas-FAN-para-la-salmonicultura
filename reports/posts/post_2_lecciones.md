# Lo que aprendí al fallar el backtest de una alerta temprana de FAN

**Post de cierre / lecciones · borrador para publicar**

Hace poco terminé un proyecto personal de monitoreo de floraciones algales nocivas (FAN) para la salmonicultura chilena. La idea inicial era construir un sistema que diera señales con 7–14 días de anticipación usando datos satelitales abiertos. El backtest no cumplió el criterio: **0 de 3 eventos evaluables con alerta en la ventana**. Sigo contento con el proyecto, aunque por razones distintas a las que había imaginado.

## 1. El resultado negativo es el resultado

Es fácil presentar un monitor diciendo “en Magallanes sí hubo señal” y omitir que la regla no la convirtió en alerta a tiempo. Yo tenía un criterio pre-registrado. No se cumplió. Ajustar el umbral o la persistencia después de ver los tres eventos habría sido construir una conclusión a medida.

La frase que más me sirvió fue: **no es evidencia de imposibilidad; es evidencia de que esta regla, con estos datos y esta resolución, no está validada**. Hay una diferencia grande entre esas dos afirmaciones.

## 2. As-of es una decisión de producto

El backtest solo podía usar información disponible en cada emisión, con latencias reales: CHL 4 km ~8 días, ERA5 5 días, física 60 días (supuesto). La resolución y la latencia no son detalles de ingeniería: determinan qué pregunta se puede responder y a qué costo. Un monitor honesto con retraso explícito me parece más útil que una alerta que promete una fecha que los datos no pueden sostener.

## 3. Las fechas de los eventos son método

Al construir el catálogo de fuentes apareció algo incómodo: Reloncaví 2016 estaba etiquetado como “abril” en mi análisis previo, pero los papers de Mardones (2021) y León-Muñoz (2018) lo sitúan en el verano austral, **febrero–marzo**. Actualicé la fecha de referencia y repetí el backtest. El resultado no cambió (0/3), pero la conclusión quedó mucho mejor sustentada. Un evento no es solo un número y una fecha: también es una lectura de la fuente.

## 4. La trazabilidad de citas vale oro

Para el catálogo de eventos armé un corpus de 33 fragmentos de 10 fuentes primarias y un esquema que exige una cita textual por campo. El extractor LLM solo puede devolver un valor si puede respaldarlo con un fragmento; si no, devuelve `null`. El golden set de 20 fragmentos dio F1 = 1,00 en los cinco campos evaluados.

No me interesa un catálogo que suene bien. Me interesa poder rastrear cada número hasta un párrafo de SERNAPESCA o de un paper. Esa disciplina también sirve cuando el resultado es negativo: permite mostrar qué se sabe y qué no.

## 5. Un buen pivote no es un fracaso disfrazado

El producto vigente es un **monitor semanal/nowcast**: barre 21 centros C4, reporta la frescura de las fuentes, no imputa huecos y muestra el resultado negativo del backtest en el propio dashboard. Al corte 2026-12-14 hay 7 centros con anomalía moderada, 11 sin anomalía y 3 sin dato. No es alerta oficial ni predicción; es un producto diferente, y aprendí que conviene nombrarlo así.

## 6. Lo que falta

- Más eventos y una validación prospectiva real.
- Datos in-situ y de toxicidad que permitan validar la señal.
- 300 m de manera operativa; hoy la latencia de ~2 meses lo deja fuera del barrido semanal.
- Un scheduler y publicación externa; la automatización actual es local y requiere que la ingesta actualice los datos.
- Una nota de pricing paramétrico: no la escribí porque no hay señal validada que justifique un trigger. Mardones et al. (2021) muestran que la magnitud de mortalidad no correlaciona simplemente con la abundancia celular; eso es un recordatorio de que el basis risk no es un detalle.

## 7. Lo que me llevo

Tres cosas: **pre-registrar la hipótesis, aceptar el resultado y documentar los límites con el mismo cuidado que los aciertos**. Un proyecto de datos abiertos gana credibilidad cuando puede mostrar dónde falló y por qué.

Gracias a quienes comparten datos, papers y noticias públicas. Sin esas fuentes, este ejercicio no habría sido posible.

Repositorio: <https://github.com/JulioPradenas/fan-salmonicultura-chile>

---

*Ejercicio independiente con datos abiertos. No es una alerta oficial ni reemplaza a IFOP, SERNAPESCA ni el monitoreo in-situ. La ausencia de anomalía no implica ausencia de riesgo.*
