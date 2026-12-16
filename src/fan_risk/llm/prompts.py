"""Prompt del extractor por fragmento (E5.2)."""

from __future__ import annotations


def construir_prompt(texto: str, fecha_publicacion: str | None = None) -> str:
    fecha = fecha_publicacion or "desconocida"
    return f"""Eres un extractor de datos científicos. Devuelve SOLO un objeto JSON válido, sin markdown ni explicaciones.

Fragmento textual (no cambies ni parafrasees la cita):
\"\"\"
{texto}
\"\"\"

Metadato: fecha_publicacion={fecha}

Extrae SOLO los campos que el fragmento respalda explícitamente. Si un campo no está respaldado, su valor MUST ser null.
Claves exactas: taxon, fecha_inicio, fecha_fin, region, toneladas.

Reglas:
- taxon: nombre científico completo (por ejemplo, Heterosigma akashiwo). No lo deduzcas si no aparece.
- fecha_inicio / fecha_fin: fechas del evento o de la activación de contingencia, en formato YYYY-MM-DD. Si el fragmento da un rango de meses (por ejemplo, February-March de 2016), usa el primer día del primer mes y el último día del último mes. Si solo da una estación o un año sin meses (por ejemplo, "austral summer 2016"), deja null. Si dice "mediados de septiembre" o similar sin día exacto, deja null (no inventes 2026-09-15). No uses fechas de reportes, balances, "al día ...", ni fechas de cosecha o fiscalización como inicio/fin del evento. Un intervalo de activación de planes ("entre X y Y ... activaron planes") reporta fecha_inicio=X y no implica fecha_fin (déjala null salvo que el texto diga término/cierre). Si dice "hoy" o un día/mes sin año, usa el año de fecha_publicacion. Si el fragmento dice que una fecha exacta corresponde a la activación de la contingencia (por ejemplo, "hoy 08 de octubre ... activaron contingencia"), usa esa fecha como fecha_inicio, aunque antes mencione una fecha vaga. Si dice que se informó el término/cierre y hay una fecha explícita, úsala como fecha_fin. No uses "el día de hoy" de una medida accesoria (inicio de cosecha, monitoreo, fiscalización) como fecha del evento.
- region: solo región administrativa chilena explícitamente nombrada ("Los Lagos" o "Magallanes"/"Magallanes y Antártica Chilena"). No uses países, gentilicios ("Chilean"), ciudades, islas, fiordos, "Patagonia", "Chiloé" ni la región de destino de residuos.
- toneladas: cifra numérica en toneladas del evento (mortalidad, retiro, biomasa afectada o peces muertos). Usa punto decimal y no extraigas dólares, número de centros, biomasa activa de la ACS ni umbrales genéricos.
- cita para cada campo: subcadena LITERAL del fragmento; no parafrasees ni cambies puntuación. Debe respaldar ese valor.
- Formato de cada campo no nulo: {{"valor": "...", "cita": "..."}}. Para toneladas, valor numérico.
- Formato de cada campo nulo: null.
- No agregues claves extra.

Ejemplo de forma (no de contenido):
{{"taxon": {{"valor": "...", "cita": "..."}}, "fecha_inicio": null, "fecha_fin": null, "region": null, "toneladas": {{"valor": 123.4, "cita": "..."}}}}
"""
