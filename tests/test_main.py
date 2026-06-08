# tests/test_main.py
import json

import app.main as main_module
from fastapi.testclient import TestClient


def test_index_served():
    client = TestClient(main_module.app)
    resp = client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]


def test_models_route(monkeypatch):
    async def fake_list_models(endpoint, client=None):
        return ["google/gemma-3-4b"]
    monkeypatch.setattr(main_module, "list_models", fake_list_models)
    client = TestClient(main_module.app)
    resp = client.get("/models?endpoint=lmstudio")
    assert resp.status_code == 200
    assert resp.json() == {"models": ["google/gemma-3-4b"]}


def test_models_route_unknown_endpoint():
    client = TestClient(main_module.app)
    resp = client.get("/models?endpoint=nope")
    assert resp.status_code == 400


def _parse_sse(body: str):
    """Parse an SSE stream into a list of (event, data) frames.

    Default event type is 'message' when no `event:` line is present.
    """
    frames = []
    for block in body.split("\n\n"):
        block = block.strip("\n")
        if not block:
            continue
        event = "message"
        data_lines = []
        for line in block.split("\n"):
            if line.startswith("event:"):
                event = line[len("event:"):].strip()
            elif line.startswith("data:"):
                data_lines.append(line[len("data:"):].strip())
        frames.append((event, "\n".join(data_lines)))
    return frames


def test_translate_streams(monkeypatch):
    async def fake_stream(text, src, tgt, model, endpoint, client=None):
        for token in ["Hel", "lo"]:
            yield token
    monkeypatch.setattr(main_module, "stream_translate", fake_stream)
    client = TestClient(main_module.app)
    resp = client.post("/translate", json={
        "text": "Bonjour", "endpoint": "lmstudio",
        "model": "google/gemma-3-4b",
    })
    assert resp.status_code == 200

    frames = _parse_sse(resp.text)
    events = [event for event, _ in frames]

    # meta event must come first (the UI relies on this ordering).
    assert events[0] == "meta"
    # token frames carry the default 'message' event type.
    assert events[1:3] == ["message", "message"]
    # stream is terminated by a single done event.
    assert events[-1] == "done"

    # meta payload reports the resolved direction; 'Bonjour' detects as fr -> en.
    assert json.loads(frames[0][1]) == {"source": "fr", "target": "en"}
    # tokens are emitted as {"token": ...} frames, in order.
    assert json.loads(frames[1][1]) == {"token": "Hel"}
    assert json.loads(frames[2][1]) == {"token": "lo"}
    # terminal done frame carries an empty object.
    assert json.loads(frames[-1][1]) == {}


def test_translate_unknown_source_rejected():
    client = TestClient(main_module.app)
    for bad in ("de", "EN", "FR", "es", ""):
        resp = client.post("/translate", json={
            "text": "hello", "endpoint": "lmstudio",
            "model": "google/gemma-3-4b", "source": bad,
        })
        assert resp.status_code == 400, f"source={bad!r} should be rejected"
        # No bogus meta/error stream leaks through.
        assert "event: meta" not in resp.text


def test_translate_mid_stream_error_emits_error_event(monkeypatch):
    async def boom_stream(text, src, tgt, model, endpoint, client=None):
        yield "Hel"
        raise RuntimeError("backend exploded")
    monkeypatch.setattr(main_module, "stream_translate", boom_stream)
    client = TestClient(main_module.app)
    resp = client.post("/translate", json={
        "text": "Bonjour", "endpoint": "lmstudio",
        "model": "google/gemma-3-4b",
    })
    # Mid-stream failure is caught and surfaced inside the SSE stream, not as
    # an aborted/non-200 response.
    assert resp.status_code == 200

    frames = _parse_sse(resp.text)
    events = [event for event, _ in frames]

    # meta first, then the token that made it through, then error, then done.
    assert events[0] == "meta"
    assert ("message", json.dumps({"token": "Hel"})) in frames
    assert "error" in events
    assert events[-1] == "done"

    error_frame = next(data for event, data in frames if event == "error")
    assert json.loads(error_frame) == {"message": "backend exploded"}
