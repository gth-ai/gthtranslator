# tests/test_llm.py
import httpx
import pytest
from app.llm import list_models, stream_translate


def _models_handler(request):
    return httpx.Response(200, json={"data": [
        {"id": "google/gemma-3-4b"},
        {"id": "lemon-mint_-_gemma-2b-translation-v0.103"},
    ]})


async def test_list_models_parses_ids():
    transport = httpx.MockTransport(_models_handler)
    async with httpx.AsyncClient(transport=transport) as client:
        models = await list_models("http://x/v1", client=client)
    assert models == [
        "google/gemma-3-4b",
        "lemon-mint_-_gemma-2b-translation-v0.103",
    ]


_SSE_BODY = (
    'data: {"choices":[{"delta":{"content":"Hel"}}]}\n\n'
    'data: {"choices":[{"delta":{"content":"lo"}}]}\n\n'
    'data: [DONE]\n\n'
)


def _chat_handler(request):
    return httpx.Response(200, text=_SSE_BODY,
                          headers={"content-type": "text/event-stream"})


async def test_stream_translate_yields_deltas():
    transport = httpx.MockTransport(_chat_handler)
    async with httpx.AsyncClient(transport=transport) as client:
        chunks = [c async for c in stream_translate(
            "Bonjour", "fr", "en", "google/gemma-3-4b",
            "http://x/v1", client=client)]
    assert "".join(chunks) == "Hello"


_SSE_BODY_MESSY = (
    'data: {"choices":[{"delta":{"content":"Hel"}}]}\n\n'
    'data: not-json\n\n'
    'data: {"choices":[{"delta":{}}]}\n\n'
    'data: {"choices":[{"delta":{"content":"lo"}}]}\n\n'
    'data: [DONE]\n\n'
)


def _messy_chat_handler(request):
    return httpx.Response(200, text=_SSE_BODY_MESSY,
                          headers={"content-type": "text/event-stream"})


async def test_stream_translate_skips_malformed_lines():
    transport = httpx.MockTransport(_messy_chat_handler)
    async with httpx.AsyncClient(transport=transport) as client:
        chunks = [c async for c in stream_translate(
            "Bonjour", "fr", "en", "google/gemma-3-4b",
            "http://x/v1", client=client)]
    assert "".join(chunks) == "Hello"


def _chat_error_handler(request):
    return httpx.Response(500, text="boom")


async def test_stream_translate_raises_on_http_error():
    transport = httpx.MockTransport(_chat_error_handler)
    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(httpx.HTTPStatusError):
            [c async for c in stream_translate(
                "Bonjour", "fr", "en", "google/gemma-3-4b",
                "http://x/v1", client=client)]


def _models_error_handler(request):
    return httpx.Response(404, text="not found")


async def test_list_models_raises_on_http_error():
    transport = httpx.MockTransport(_models_error_handler)
    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(httpx.HTTPStatusError):
            await list_models("http://x/v1", client=client)
