"""Cliente REST mínimo para Gemini, sin imprimir la clave."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_MODEL = "gemini-3.5-flash-lite"
API_BASE = "https://generativelanguage.googleapis.com/v1beta"


def cargar_api_key(env_path: str | Path = ".env") -> str:
    """Lee GEMINI_API_KEY del entorno o de .env (sin exponerla)."""
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key:
        return key
    path = Path(env_path)
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            if name.strip() == "GEMINI_API_KEY":
                key = value.strip()
                break
    if not key:
        raise RuntimeError("GEMINI_API_KEY vacía: no se puede llamar a Gemini")
    return key


def _extraer_texto(respuesta: dict) -> str:
    candidatos = respuesta.get("candidates") or []
    if not candidatos:
        raise RuntimeError("Gemini no devolvió candidatos")
    partes = candidatos[0].get("content", {}).get("parts", [])
    textos = [str(p.get("text", "")) for p in partes if p.get("text")]
    if not textos:
        raise RuntimeError("Gemini devolvió una respuesta sin texto")
    return "\n".join(textos)


def parsear_json(texto: str) -> dict:
    """Parsea JSON, tolerando cercas markdown alrededor."""
    limpio = texto.strip()
    limpio = re.sub(r"^```(?:json)?\s*", "", limpio)
    limpio = re.sub(r"\s*```$", "", limpio)
    try:
        data = json.loads(limpio)
    except json.JSONDecodeError:
        inicio, fin = limpio.find("{"), limpio.rfind("}")
        if inicio < 0 or fin <= inicio:
            raise
        data = json.loads(limpio[inicio : fin + 1])
    if not isinstance(data, dict):
        raise ValueError("la respuesta JSON no es un objeto")
    return data


def llamar_gemini(
    prompt: str,
    *,
    model: str = DEFAULT_MODEL,
    api_key: str | None = None,
    timeout: int = 120,
) -> str:
    key = api_key or cargar_api_key()
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0, "responseMimeType": "application/json"},
    }
    req = urllib.request.Request(
        f"{API_BASE}/models/{model}:generateContent?key={key}",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as exc:
        detalle = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"Gemini HTTP {exc.code}: {detalle}") from exc
    return _extraer_texto(data)
