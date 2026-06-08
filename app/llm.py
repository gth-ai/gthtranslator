# app/llm.py
"""Async client for any OpenAI-compatible local backend."""
import json
from typing import AsyncIterator, Optional

import httpx

from app.prompts import build_messages

_TIMEOUT = httpx.Timeout(10.0, read=300.0)


async def list_models(endpoint: str, client: Optional[httpx.AsyncClient] = None) -> list[str]:
    own = client is None
    client = client or httpx.AsyncClient(timeout=_TIMEOUT)
    try:
        resp = await client.get(f"{endpoint}/models")
        resp.raise_for_status()
        return [m["id"] for m in resp.json().get("data", [])]
    finally:
        if own:
            await client.aclose()


async def stream_translate(
    text: str, src: str, tgt: str, model: str, endpoint: str,
    client: Optional[httpx.AsyncClient] = None,
) -> AsyncIterator[str]:
    own = client is None
    client = client or httpx.AsyncClient(timeout=_TIMEOUT)
    payload = {
        "model": model,
        "messages": build_messages(text, src, tgt),
        "stream": True,
        "temperature": 0.2,
    }
    try:
        async with client.stream("POST", f"{endpoint}/chat/completions", json=payload) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line.startswith("data:"):
                    continue
                data = line[len("data:"):].strip()
                if data == "[DONE]":
                    break
                try:
                    delta = json.loads(data)["choices"][0]["delta"]
                except (json.JSONDecodeError, KeyError, IndexError):
                    continue
                content = delta.get("content")
                if content:
                    yield content
    finally:
        if own:
            await client.aclose()
