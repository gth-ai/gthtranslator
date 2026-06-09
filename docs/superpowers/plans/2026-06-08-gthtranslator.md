# gthtranslator Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a single-page web app for real-time FR↔EN translation with token streaming, served by FastAPI and powered by any OpenAI-compatible local backend (Ollama or LMStudio).

**Architecture:** FastAPI relays browser requests to a local `/v1/chat/completions` endpoint with `stream: true`, forwarding token deltas to the browser over Server-Sent Events. Source language is auto-detected (FR/EN) with a manual swap override. Pure helper modules (`detect`, `prompts`, `config`) are unit-tested; the network layer (`llm`) is tested with a mocked httpx transport.

**Tech Stack:** Python 3.14, FastAPI, uvicorn, httpx, pytest; vanilla HTML/CSS/JS (no build step).

---

## File Structure

```
apps/gthtranslator/
├── pyproject.toml          # deps + pytest config
├── app/
│   ├── __init__.py
│   ├── config.py           # endpoints + defaults (pure constants)
│   ├── detect.py           # language detection (pure)
│   ├── prompts.py          # prompt builder (pure)
│   ├── llm.py              # async httpx client: list_models, stream_translate
│   └── main.py             # FastAPI app + routes
├── static/
│   └── index.html          # single-page UI + JS
└── tests/
    ├── test_detect.py
    ├── test_prompts.py
    ├── test_llm.py
    └── test_main.py
```

**Responsibilities:**
- `config.py` — known endpoint URLs and defaults; no logic.
- `detect.py` — `detect_lang(text)` and `target_of(src)`; pure functions.
- `prompts.py` — `build_messages(text, src, tgt)`; pure function.
- `llm.py` — all network I/O; everything else stays offline-testable.
- `main.py` — wiring only: routes call the helpers and relay the stream.

---

## Task 0: Project setup

**Files:**
- Create: `apps/gthtranslator/pyproject.toml`
- Create: `apps/gthtranslator/app/__init__.py` (empty)
- Create: `apps/gthtranslator/tests/__init__.py` (empty)

- [ ] **Step 1: Create `pyproject.toml`**

```toml
[project]
name = "gthtranslator"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.110",
    "uvicorn>=0.29",
    "httpx>=0.27",
]

[project.optional-dependencies]
dev = ["pytest>=8.0", "pytest-asyncio>=0.23"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

- [ ] **Step 2: Create empty package markers**

Create `app/__init__.py` and `tests/__init__.py` as empty files.

- [ ] **Step 3: Create venv and install**

```bash
cd apps/gthtranslator
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```
Expected: installs fastapi, uvicorn, httpx, pytest, pytest-asyncio.

- [ ] **Step 4: Initialize git and commit**

```bash
cd apps/gthtranslator
git init
printf '.venv/\n__pycache__/\n*.pyc\n' > .gitignore
git add pyproject.toml app/__init__.py tests/__init__.py .gitignore
git commit -m "chore: scaffold gthtranslator project"
```

---

## Task 1: Language detection (`detect.py`)

**Files:**
- Create: `apps/gthtranslator/app/detect.py`
- Test: `apps/gthtranslator/tests/test_detect.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_detect.py
from app.detect import detect_lang, target_of


def test_detect_french_by_stopwords():
    assert detect_lang("Bonjour, je suis très content de vous voir") == "fr"


def test_detect_english_by_stopwords():
    assert detect_lang("Hello, I am very happy to see you today") == "en"


def test_detect_french_by_accents():
    assert detect_lang("Ça déçà résumé") == "fr"


def test_detect_defaults_to_english_when_ambiguous():
    assert detect_lang("OK 123") == "en"


def test_target_of_flips_language():
    assert target_of("fr") == "en"
    assert target_of("en") == "fr"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_detect.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.detect'`.

- [ ] **Step 3: Write minimal implementation**

```python
# app/detect.py
"""Heuristic FR/EN language detection (no external deps)."""

_FR_STOPWORDS = {
    "je", "tu", "il", "elle", "nous", "vous", "ils", "le", "la", "les",
    "un", "une", "des", "et", "est", "suis", "très", "vous", "de", "du",
    "que", "qui", "pas", "plus", "avec", "pour", "dans", "sur", "bonjour",
}
_EN_STOPWORDS = {
    "i", "you", "he", "she", "we", "they", "the", "a", "an", "and", "is",
    "am", "are", "very", "of", "to", "that", "which", "not", "with", "for",
    "in", "on", "hello", "happy", "see", "today",
}
_FR_ACCENTS = set("àâäçéèêëîïôöùûüœ")


def detect_lang(text: str) -> str:
    """Return 'fr' or 'en'. Defaults to 'en' when no signal."""
    lowered = text.lower()
    if any(ch in _FR_ACCENTS for ch in lowered):
        return "fr"
    words = [w.strip(".,!?;:\"'()") for w in lowered.split()]
    fr_hits = sum(1 for w in words if w in _FR_STOPWORDS)
    en_hits = sum(1 for w in words if w in _EN_STOPWORDS)
    if fr_hits > en_hits:
        return "fr"
    return "en"


def target_of(src: str) -> str:
    """Return the opposite language code."""
    return "en" if src == "fr" else "fr"
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_detect.py -v`
Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add app/detect.py tests/test_detect.py
git commit -m "feat: heuristic FR/EN language detection"
```

---

## Task 2: Prompt builder (`prompts.py`)

**Files:**
- Create: `apps/gthtranslator/app/prompts.py`
- Test: `apps/gthtranslator/tests/test_prompts.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_prompts.py
from app.prompts import build_messages, LANG_NAMES


def test_build_messages_structure():
    msgs = build_messages("Bonjour", "fr", "en")
    assert len(msgs) == 2
    assert msgs[0]["role"] == "system"
    assert msgs[1]["role"] == "user"
    assert msgs[1]["content"] == "Bonjour"


def test_build_messages_uses_full_language_names():
    msgs = build_messages("Bonjour", "fr", "en")
    assert "French" in msgs[0]["content"]
    assert "English" in msgs[0]["content"]


def test_build_messages_instructs_translation_only():
    msgs = build_messages("Hello", "en", "fr")
    assert "only" in msgs[0]["content"].lower()


def test_lang_names_cover_both():
    assert LANG_NAMES["fr"] == "French"
    assert LANG_NAMES["en"] == "English"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_prompts.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.prompts'`.

- [ ] **Step 3: Write minimal implementation**

```python
# app/prompts.py
"""Build OpenAI chat messages for a translation request."""

LANG_NAMES = {"fr": "French", "en": "English"}


def build_messages(text: str, src: str, tgt: str) -> list[dict]:
    src_name = LANG_NAMES[src]
    tgt_name = LANG_NAMES[tgt]
    system = (
        f"You are a professional translator. Translate the user's message "
        f"from {src_name} to {tgt_name}. Output ONLY the translation — no "
        f"notes, no explanations, no quotes, no preamble."
    )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": text},
    ]
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_prompts.py -v`
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add app/prompts.py tests/test_prompts.py
git commit -m "feat: translation prompt builder"
```

---

## Task 3: Config constants (`config.py`)

**Files:**
- Create: `apps/gthtranslator/app/config.py`

- [ ] **Step 1: Write the implementation**

```python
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
```

- [ ] **Step 2: Sanity-check import**

Run: `.venv/bin/python -c "from app.config import ENDPOINTS, resolve_endpoint; print(resolve_endpoint('lmstudio'))"`
Expected: prints `http://localhost:1234/v1`.

- [ ] **Step 3: Commit**

```bash
git add app/config.py
git commit -m "feat: backend config constants"
```

---

## Task 4: LLM client (`llm.py`)

**Files:**
- Create: `apps/gthtranslator/app/llm.py`
- Test: `apps/gthtranslator/tests/test_llm.py`

- [ ] **Step 1: Write the failing tests (mocked httpx transport)**

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_llm.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.llm'`.

- [ ] **Step 3: Write minimal implementation**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_llm.py -v`
Expected: 2 passed.

Note: `MockTransport` with `client.stream()` replays the full body through `aiter_lines()`, so the SSE parsing path is exercised.

- [ ] **Step 5: Commit**

```bash
git add app/llm.py tests/test_llm.py
git commit -m "feat: async OpenAI-compatible LLM client with SSE streaming"
```

---

## Task 5: FastAPI app (`main.py`)

**Files:**
- Create: `apps/gthtranslator/app/main.py`
- Test: `apps/gthtranslator/tests/test_main.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_main.py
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
    body = resp.text
    assert "Hel" in body and "lo" in body
    # detected source 'fr' is reported in a meta event
    assert "fr" in body
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_main.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.main'`.

- [ ] **Step 3: Write minimal implementation**

```python
# app/main.py
"""FastAPI app: serves the UI, lists models, streams translations as SSE."""
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from app.config import DEFAULT_ENDPOINT, DEFAULT_MODEL, ENDPOINTS, resolve_endpoint
from app.detect import detect_lang, target_of
from app.llm import list_models, stream_translate

app = FastAPI(title="gthtranslator")
_STATIC = Path(__file__).resolve().parent.parent / "static"


class TranslateRequest(BaseModel):
    text: str
    endpoint: str = DEFAULT_ENDPOINT
    model: str = DEFAULT_MODEL
    source: str | None = None  # manual override; None = auto-detect


@app.get("/")
async def index():
    return FileResponse(_STATIC / "index.html")


@app.get("/models")
async def models(endpoint: str = DEFAULT_ENDPOINT):
    try:
        base = resolve_endpoint(endpoint)
    except KeyError:
        raise HTTPException(status_code=400, detail="Unknown endpoint")
    try:
        return {"models": await list_models(base)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Backend unreachable: {exc}")


@app.post("/translate")
async def translate(req: TranslateRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Empty input")
    try:
        base = resolve_endpoint(req.endpoint)
    except KeyError:
        raise HTTPException(status_code=400, detail="Unknown endpoint")

    src = req.source or detect_lang(req.text)
    tgt = target_of(src)

    async def event_stream():
        # meta event first: report resolved direction to the UI
        yield f"event: meta\ndata: {json.dumps({'source': src, 'target': tgt})}\n\n"
        try:
            async for token in stream_translate(req.text, src, tgt, req.model, base):
                yield f"data: {json.dumps({'token': token})}\n\n"
        except Exception as exc:
            yield f"event: error\ndata: {json.dumps({'message': str(exc)})}\n\n"
        yield "event: done\ndata: {}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_main.py -v`
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add app/main.py tests/test_main.py
git commit -m "feat: FastAPI routes for index, models, and SSE translate"
```

---

## Task 6: Single-page UI (`static/index.html`)

**Files:**
- Create: `apps/gthtranslator/static/index.html`

- [ ] **Step 1: Write the page**

```html
<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>gthtranslator — FR ↔ EN</title>
<style>
  :root { --bg:#0f1115; --panel:#1a1d24; --fg:#e6e6e6; --accent:#4f8cff; --muted:#8a93a3; }
  * { box-sizing: border-box; }
  body { margin:0; font:15px/1.5 system-ui, sans-serif; background:var(--bg); color:var(--fg); }
  header { padding:14px 20px; border-bottom:1px solid #262a33; display:flex; gap:14px; align-items:center; flex-wrap:wrap; }
  header h1 { font-size:16px; margin:0 12px 0 0; }
  select, button { background:var(--panel); color:var(--fg); border:1px solid #2c313b; border-radius:8px; padding:7px 10px; font:inherit; }
  button { cursor:pointer; }
  button.primary { background:var(--accent); border-color:var(--accent); color:#fff; font-weight:600; }
  button:disabled { opacity:.5; cursor:default; }
  .badge { color:var(--muted); font-size:13px; }
  main { display:grid; grid-template-columns:1fr auto 1fr; gap:14px; padding:20px; align-items:stretch; }
  textarea { width:100%; height:55vh; resize:vertical; background:var(--panel); color:var(--fg); border:1px solid #2c313b; border-radius:12px; padding:14px; font:inherit; }
  .col h2 { font-size:13px; color:var(--muted); margin:0 0 8px; text-transform:uppercase; letter-spacing:.05em; }
  .mid { display:flex; flex-direction:column; justify-content:center; gap:10px; }
  .err { color:#ff7676; padding:0 20px; min-height:20px; }
  @media (max-width:800px){ main{ grid-template-columns:1fr; } textarea{ height:34vh; } }
</style>
</head>
<body>
<header>
  <h1>gthtranslator</h1>
  <label class="badge">Backend
    <select id="endpoint">
      <option value="lmstudio">LMStudio</option>
      <option value="ollama">Ollama</option>
    </select>
  </label>
  <label class="badge">Modèle <select id="model"></select></label>
  <span class="badge" id="direction">auto</span>
  <button id="swap" title="Forcer le sens">⇄ swap</button>
  <button id="translate" class="primary">Traduire</button>
</header>
<div class="err" id="err"></div>
<main>
  <div class="col"><h2 id="srcLabel">Source</h2><textarea id="src" placeholder="Tape ou colle ton texte…"></textarea></div>
  <div class="mid"></div>
  <div class="col"><h2 id="tgtLabel">Traduction</h2><textarea id="tgt" readonly placeholder="…"></textarea></div>
</main>
<script>
const $ = (id) => document.getElementById(id);
let forcedSource = null;  // null = auto-detect; else 'fr'/'en'

async function loadModels() {
  const ep = $("endpoint").value;
  $("err").textContent = "";
  try {
    const r = await fetch(`/models?endpoint=${ep}`);
    if (!r.ok) throw new Error((await r.json()).detail || r.statusText);
    const { models } = await r.json();
    $("model").innerHTML = models.map(m => `<option>${m}</option>`).join("");
    const def = models.find(m => m.includes("gemma-3-4b"));
    if (def) $("model").value = def;
  } catch (e) {
    $("err").textContent = "Backend injoignable — lance LMStudio ou Ollama. (" + e.message + ")";
  }
}

function setDirection(src, tgt) {
  const names = { fr: "Français", en: "English" };
  $("direction").textContent = `${names[src]} → ${names[tgt]}`;
  $("srcLabel").textContent = names[src];
  $("tgtLabel").textContent = names[tgt];
}

$("swap").onclick = () => {
  // cycle: auto -> fr -> en -> auto
  forcedSource = forcedSource === null ? "fr" : forcedSource === "fr" ? "en" : null;
  $("direction").textContent = forcedSource ? `forcé: ${forcedSource}` : "auto";
};

$("endpoint").onchange = loadModels;

async function translate() {
  const text = $("src").value.trim();
  if (!text) return;
  $("tgt").value = "";
  $("err").textContent = "";
  $("translate").disabled = true;
  try {
    const resp = await fetch("/translate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text, endpoint: $("endpoint").value,
        model: $("model").value, source: forcedSource,
      }),
    });
    if (!resp.ok) throw new Error((await resp.json()).detail || resp.statusText);
    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buf = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      const events = buf.split("\n\n");
      buf = events.pop();
      for (const ev of events) {
        const isMeta = ev.includes("event: meta");
        const isErr = ev.includes("event: error");
        const dataLine = ev.split("\n").find(l => l.startsWith("data:"));
        if (!dataLine) continue;
        const data = JSON.parse(dataLine.slice(5).trim());
        if (isMeta) setDirection(data.source, data.target);
        else if (isErr) $("err").textContent = data.message;
        else if (data.token) $("tgt").value += data.token;
      }
    }
  } catch (e) {
    $("err").textContent = e.message;
  } finally {
    $("translate").disabled = false;
  }
}

$("translate").onclick = translate;
$("src").addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key === "Enter") translate();
});
loadModels();
</script>
</body>
</html>
```

- [ ] **Step 2: Manual smoke test (requires LMStudio running with gemma-3-4b loaded)**

```bash
cd apps/gthtranslator
.venv/bin/python -m uvicorn app.main:app --port 8000
```
Open http://localhost:8000 — type "Bonjour, comment ça va ?", click Traduire, confirm the English translation streams in token by token and the direction badge reads "Français → English".

- [ ] **Step 3: Commit**

```bash
git add static/index.html
git commit -m "feat: single-page streaming translation UI"
```

---

## Task 7: Full suite + README

**Files:**
- Create: `apps/gthtranslator/README.md`

- [ ] **Step 1: Run the full test suite**

Run: `.venv/bin/pytest -v`
Expected: all tests pass (detect 5, prompts 4, llm 2, main 4).

- [ ] **Step 2: Write README**

```markdown
# gthtranslator

Real-time FR↔EN translation, streamed token by token, powered by a local
OpenAI-compatible backend (LMStudio or Ollama).

## Run

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m uvicorn app.main:app --port 8000
```

Open http://localhost:8000. Pick a backend and model, type text, click Traduire.

## Requirements

- LMStudio (`:1234`) with a model loaded, or Ollama (`:11434`) running.
- Default model: `google/gemma-3-4b`. The dedicated
  `lemon-mint_-_gemma-2b-translation-v0.103` model is also a good test target.

## Test

```bash
.venv/bin/pytest -v
```
```

- [ ] **Step 3: Commit**

```bash
git add README.md
git commit -m "docs: add README"
```

---

## Self-Review Notes

- **Spec coverage:** config (T3), detect (T1), prompts (T2), llm streaming (T4), FastAPI routes `/`, `/models`, `/translate` (T5), single-page UI with endpoint+model dropdowns, detected-lang badge, manual swap (T6), error handling — backend unreachable (T5 `/models` 502 + UI message; T6 catch), empty input (T5 400). All spec sections mapped.
- **Placeholder scan:** none — every code step contains complete code.
- **Type consistency:** `detect_lang`/`target_of` (T1) reused in T5; `build_messages` (T2) reused in T4; `list_models`/`stream_translate` signatures defined in T4 match calls and monkeypatch fakes in T5; `resolve_endpoint` (T3) reused in T5. SSE event shapes (`meta`/`data token`/`error`/`done`) emitted in T5 match the parser in T6.
- **Note:** debounced as-you-type translation deliberately omitted (spec out-of-scope); Cmd/Ctrl+Enter shortcut added as a low-cost convenience, consistent with the "Translate button" decision.
```
