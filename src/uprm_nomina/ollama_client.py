from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any


class OllamaError(RuntimeError):
    pass


def generate_json(
    prompt: str,
    model: str = "llama3.1",
    base_url: str = "http://127.0.0.1:11434",
    timeout_seconds: int = 120,
) -> dict[str, Any]:
    url = f"{base_url.rstrip('/')}/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.1},
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.URLError as exc:
        raise OllamaError(
            f"Could not reach Ollama at {base_url}. Make sure Ollama is running and the model is installed."
        ) from exc

    try:
        payload = json.loads(body)
    except json.JSONDecodeError as exc:
        raise OllamaError(f"Invalid response from Ollama: {body[:500]}") from exc

    raw_text = payload.get("response", "")
    if not isinstance(raw_text, str) or not raw_text.strip():
        raise OllamaError(f"Ollama returned empty response: {payload}")

    return _parse_json_text(raw_text)


def _parse_json_text(text: str) -> dict[str, Any]:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = stripped.strip("`")
        if stripped.startswith("json"):
            stripped = stripped[4:].strip()
    try:
        value = json.loads(stripped)
    except json.JSONDecodeError as exc:
        raise OllamaError(f"Ollama did not return valid JSON: {text[:800]}") from exc
    if not isinstance(value, dict):
        raise OllamaError("Ollama JSON root must be an object")
    return value

