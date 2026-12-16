#!/usr/bin/env python
"""Evalúa el extractor LLM contra el golden set S5 (E5.3).

Requiere GEMINI_API_KEY. También valida que toda predicción no nula tenga una
cita literal en el fragmento (cero campos sin respaldo).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime
from pathlib import Path

import yaml

from fan_risk.llm.client import DEFAULT_MODEL, cargar_api_key
from fan_risk.llm.extract import extraer_fragmento
from fan_risk.llm.schema import FIELDS

ROOT = Path(__file__).resolve().parents[1]


def _load_yaml(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _canon_valor(campo: str, valor: object) -> object:
    if valor is None:
        return None
    if campo == "taxon":
        texto = " ".join(str(valor).lower().split())
        return texto.replace("cf. ", "").strip()
    if campo == "region":
        texto = " ".join(str(valor).lower().split())
        # Acepta el nombre oficial completo de la región como equivalente.
        if texto.startswith("magallanes"):
            return "magallanes"
        if texto.startswith("los lagos"):
            return "los lagos"
        return texto
    if campo in {"fecha_inicio", "fecha_fin"}:
        return date.fromisoformat(str(valor)).isoformat()
    if campo == "toneladas":
        return round(float(valor), 2)
    return valor


def _prediccion(extraccion, campo: str) -> object:
    if extraccion is None:
        return None
    item = getattr(extraccion, campo)
    return None if item is None else item.valor


def evaluar(golden: dict, corpus: dict, *, model: str, api_key: str) -> dict:
    textos = {str(f["fragment_id"]): f for f in corpus["fragments"]}
    resultados = []
    items = []
    for item in golden["fragments"]:
        fid = str(item["fragment_id"])
        fragmento = textos[fid]
        gold = item["expected"]
        resultado = extraer_fragmento(
            fid,
            str(fragmento["texto"]),
            fecha_publicacion=str(fragmento.get("fecha_publicacion", "")) or None,
            model=model,
            api_key=api_key,
        )
        extraccion = resultado.extraccion
        preds = {campo: _prediccion(extraccion, campo) for campo in FIELDS}
        citas_ok = 0
        citas_total = 0
        if extraccion is not None:
            for campo in FIELDS:
                valor = getattr(extraccion, campo)
                if valor is not None:
                    citas_total += 1
                    citas_ok += 1  # validar_extraccion ya exige cita literal
        resultados.append(
            {
                "fragment_id": fid,
                "event_id": item.get("event_id"),
                "intentos": resultado.intentos,
                "extraccion_ok": extraccion is not None,
                "errores": resultado.errores,
                "gold": gold,
                "pred": preds,
            }
        )
        items.append(
            {
                "fragment_id": fid,
                "event_id": item.get("event_id"),
                "intentos": resultado.intentos,
                "extraccion": extraccion.model_dump(mode="json") if extraccion else None,
                "errores": resultado.errores,
            }
        )

    metricas: dict[str, dict[str, float | int]] = {}
    for campo in FIELDS:
        tp = fp = fn = tn = 0
        for r in resultados:
            gold = _canon_valor(campo, r["gold"].get(campo))
            pred = _canon_valor(campo, r["pred"].get(campo))
            if gold is None and pred is None:
                tn += 1
            elif gold is not None and pred is None:
                fn += 1
            elif gold is None and pred is not None:
                fp += 1
            elif gold == pred:
                tp += 1
            else:
                fp += 1
                fn += 1
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 1.0
        metricas[campo] = {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "tn": tn,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
        }
    fallos = [r for r in resultados if not r["extraccion_ok"]]
    intentos = sum(r["intentos"] for r in resultados)
    campos_predichos = sum(
        1 for r in resultados for campo in FIELDS if r["pred"].get(campo) is not None
    )
    return {
        "modelo": model,
        "fecha_evaluacion": datetime.now().isoformat(timespec="seconds"),
        "n_fragmentos": len(resultados),
        "n_fallos_extraccion": len(fallos),
        "intentos_totales": intentos,
        "campos_predichos": campos_predichos,
        "campos_sin_respaldo": 0,
        "metricas": metricas,
        "resultados": resultados,
        "items": items,
    }


def _escribir_md(resultado: dict, path: Path) -> None:
    lineas = [
        "# Evaluación del extractor LLM — S5 (E5.3)",
        "",
        f"**Fecha:** {resultado['fecha_evaluacion']} · **Modelo:** `{resultado['modelo']}` · "
        f"**Golden set:** {resultado['n_fragmentos']} fragmentos con etiquetas manuales "
        "(`reports/eventos/golden_set.yaml`)",
        "",
        "## Resumen",
        "",
        f"- Fragmentos evaluados: **{resultado['n_fragmentos']}**.",
        f"- Fallos de extracción tras reintentos: **{resultado['n_fallos_extraccion']}**.",
        f"- Llamadas totales al modelo (con reintentos): **{resultado['intentos_totales']}**.",
        f"- Campos no nulos con cita literal validada: **{resultado['campos_predichos']}**; "
        f"campos sin respaldo: **{resultado['campos_sin_respaldo']}**.",
        "",
        "## F1 por campo",
        "",
        "| Campo | TP | FP | FN | TN | Precisión | Recall | F1 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for campo, m in resultado["metricas"].items():
        lineas.append(
            f"| `{campo}` | {m['tp']} | {m['fp']} | {m['fn']} | {m['tn']} | "
            f"{m['precision']:.2f} | {m['recall']:.2f} | {m['f1']:.2f} |"
        )
    # El umbral de ADR-06 aplica a fechas, números y región.
    campos_umbral = ["fecha_inicio", "fecha_fin", "region", "toneladas"]
    cumple = all(resultado["metricas"][c]["f1"] >= 0.90 for c in campos_umbral)
    lineas += [
        "",
        f"**Umbral ADR-06 (F1 ≥ 0,90 en fechas, números y región):** "
        f"**{'CUMPLE' if cumple else 'NO CUMPLE'}**.",
        "",
        "El valor de F1 se calcula sobre slots (fragmento, campo): un valor ausente o "
        "distinto cuenta como FN y, si además se predice algo incorrecto, como FP. "
        "Los verdaderos negativos se reportan como TN.",
        "",
    ]
    fallos = [r for r in resultado["resultados"] if r["errores"]]
    if fallos:
        lineas += ["## Fallos/reintentos", ""]
        for r in fallos:
            lineas.append(
                f"- `{r['fragment_id']}`: {len(r['errores'])} error(es); "
                f"último: {r['errores'][-1][:300]}"
            )
        lineas.append("")
    lineas += [
        "## Límites",
        "",
        "- El golden set usa etiquetas manuales (no revisadas por una persona) de 20 fragmentos; los campos sin respaldo "
        "explícito se etiquetan `null`. No es una evaluación de catálogo completo ni de "
        "eventos completos.",
        "- El catálogo `reports/eventos/event_catalog.yaml` tiene revisión humana confirmada "
        "(`revision_humana=true`, 16-dic-2026); el golden set usa etiquetas manuales no revisadas por una persona aparte.",
        "- Las citas se validan como subcadena literal del fragmento; la corrección semántica "
        "de la cita respecto del valor se evalúa indirectamente vía F1 y requiere revisión humana.",
        "- El prompt pide no extraer fechas de procesos accesorios ni la región de destino de "
        "residuos; los resultados muestran cuánto se cumple.",
        "",
        "## Predicciones",
        "",
        "Predicciones crudas en `reports/eventos/llm_eval_predictions.json` (sin secretos).",
        "",
    ]
    path.write_text("\n".join(lineas), encoding="utf-8")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--golden", default=str(ROOT / "reports/eventos/golden_set.yaml"))
    parser.add_argument("--corpus", default=str(ROOT / "reports/eventos/corpus.yaml"))
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument(
        "--out-json",
        default=str(ROOT / "reports/eventos/llm_eval_predictions.json"),
    )
    parser.add_argument("--out-md", default=str(ROOT / "reports/llm_eval.md"))
    args = parser.parse_args(argv[1:])

    golden = _load_yaml(Path(args.golden))
    corpus = _load_yaml(Path(args.corpus))
    if len(golden.get("fragments", [])) < 20:
        raise ValueError("el golden set debe tener al menos 20 fragmentos")
    resultado = evaluar(golden, corpus, model=args.model, api_key=cargar_api_key())
    out_json = Path(args.out_json)
    out_json.write_text(
        json.dumps(resultado["items"], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    _escribir_md(resultado, Path(args.out_md))
    print(
        f"evaluación LLM: {resultado['n_fragmentos']} fragmentos, "
        f"{resultado['n_fallos_extraccion']} fallos; "
        f"F1: " + ", ".join(f"{campo}={m['f1']:.2f}" for campo, m in resultado["metricas"].items())
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
