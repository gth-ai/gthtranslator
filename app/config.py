# app/config.py
"""Known local backends and defaults. Override via env vars."""
import os

ENDPOINTS = {
    "lmstudio": os.environ.get("LMSTUDIO_URL", "http://localhost:1234/v1"),
    "ollama": os.environ.get("OLLAMA_URL", "http://localhost:11434/v1"),
}
DEFAULT_ENDPOINT = os.environ.get("DEFAULT_ENDPOINT", "lmstudio")
DEFAULT_MODEL = os.environ.get("DEFAULT_MODEL", "google/gemma-3-4b")


def resolve_endpoint(name: str) -> str:
    """Map an endpoint name to its base URL; raise on unknown name."""
    if name not in ENDPOINTS:
        raise KeyError(f"Unknown endpoint: {name}")
    return ENDPOINTS[name]
