# gthtranslator — Design Spec

**Date:** 2026-06-08
**Status:** Approved

## Goal

Mini web app for real-time FR↔EN translation. Text→text with token streaming.
Powered by local models served via Ollama or LMStudio, accessed through an
OpenAI-compatible API. Backend is agnostic and switchable at runtime.

## Decisions (from brainstorming)

| Topic | Decision |
|-------|----------|
| Input mode | Text → text, streamed token by token, translated live as-you-type (DeepL-style, debounced) — no Translate button |
| Backend | Agnostic — any OpenAI-compatible endpoint; toggle Ollama/LMStudio |
| UI framework | FastAPI + vanilla HTML/JS, streaming via Server-Sent Events (SSE) |
| Direction | Auto-detect source (FR/EN) with manual swap override |
| Model selection | Dynamic dropdown populated from `/v1/models`; default `gemma-3-4b` |

## Architecture

```
Browser (single HTML page + JS)
   │  POST /translate  { text, target_lang, model, endpoint }
   │  ← text/event-stream (tokens)
FastAPI server
   │  detect source language (heuristic / langdetect)
   │  build translation prompt
   │  → httpx async stream → {endpoint}/v1/chat/completions  (stream: true)
   └  relay model tokens as SSE events
```

Both Ollama (`:11434/v1`) and LMStudio (`:1234/v1`) expose OpenAI-compatible
`/v1/models` and `/v1/chat/completions`. Streaming behavior is equivalent; the
server treats them identically and only the base URL differs.

## Components

Each unit has one purpose, a clear interface, and is independently testable.

### `config.py`
Known endpoints and defaults.
- `ENDPOINTS = {"lmstudio": "http://localhost:1234/v1", "ollama": "http://localhost:11434/v1"}`
- `DEFAULT_ENDPOINT`, `DEFAULT_MODEL = "google/gemma-3-4b"`
- No logic; pure constants. Overridable via env vars.

### `detect.py`
Source-language detection.
- `detect_lang(text: str) -> "fr" | "en"` — heuristic on stop-words/accents, or
  `langdetect` if installed, constrained to {fr, en}.
- `target_of(src: str) -> str` — returns the opposite language.
- Pure functions. Fully unit-testable with FR/EN samples.

### `prompts.py`
Translation prompt builder.
- `build_messages(text, src, tgt) -> list[dict]`
- System prompt: "You are a professional translator. Translate from {src} to
  {tgt}. Output ONLY the translation — no notes, no explanations, no quotes."
- User message: the source text.
- Pure function, testable.

### `llm.py`
Async client over httpx.
- `list_models(endpoint) -> list[str]` — GET `/models`.
- `stream_translate(text, src, tgt, model, endpoint) -> AsyncIterator[str]`
  — POST `/chat/completions` with `stream: true`, yields content deltas.
- Network isolated here; testable with mocked httpx.

### `main.py`
FastAPI app and routes.
- `GET /` → serves `static/index.html`.
- `GET /models?endpoint=<name>` → JSON list of models for that endpoint.
- `POST /translate` → `StreamingResponse(media_type="text/event-stream")`;
  detects language (unless overridden), streams tokens as SSE.

### `static/index.html`
Single page, vanilla JS, no build step.
- Source textarea + target textarea.
- Endpoint dropdown (LMStudio / Ollama).
- Model dropdown (populated from `/models`; refreshed on endpoint change).
- Detected-language badge + manual swap button (force direction).
- Live as-you-type translation: a debounced `input` handler (~450ms after the
  user pauses) fires the request; no Translate button. Each keystroke aborts the
  in-flight stream (AbortController) and re-translates the whole current text; a
  monotonic run id guards against stale streams writing to the target.
- JS consumes SSE; appends tokens to target textarea live; copy button.

## Data Flow

1. On load: fetch `/models` for default endpoint, populate dropdown, default to
   `gemma-3-4b`.
2. User types; ~450ms after a pause the client sends the current text (any new
   keystroke before that aborts the in-flight stream and restarts).
3. Server detects language (FR/EN) → sets badge; manual swap overrides.
4. Server opens upstream stream, relays tokens via SSE.
5. JS streams tokens into the target textarea live; the previous translation
   stays visible until the first new token arrives (no flicker). A stale stream
   (superseded run) never writes.
6. Changing the endpoint re-fetches `/models`, repopulates the dropdown, and
   re-translates the current text.

## Error Handling

- Endpoint unreachable → clear message: "Backend injoignable — lance LMStudio
  ou Ollama."
- Model not loaded (LMStudio) → relay upstream API error to the UI.
- Stream interrupted / superseded → silently dropped (AbortError ignored); UI
  stays responsive.
- Empty input → in-flight stream aborted, target cleared, no request.

## Testing

- `detect.py`: unit tests on FR/EN samples (incl. accented/short strings).
- `prompts.py`: assert message structure and direction wording.
- `llm.py`: mock httpx; assert SSE delta parsing and model-list parsing.
- Manual: confirm live streaming with `google/gemma-3-4b` and the dedicated
  `lemon-mint_-_gemma-2b-translation-v0.103` model.

## Stack

- Python: `fastapi`, `uvicorn`, `httpx`, optional `langdetect`.
- Frontend: vanilla HTML/CSS/JS, zero build tooling.

## Out of Scope (v1)

- Voice input/output (STT/TTS).
- Languages other than FR and EN.
- Persistence / history.
