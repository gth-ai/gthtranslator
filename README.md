# gthtranslator

Real-time **FR ↔ EN** translation that runs entirely on your machine. Type and the
translation appears live, token by token, the way DeepL feels — but powered by your
own local model served through [LM Studio](https://lmstudio.ai) or
[Ollama](https://ollama.com).

No API keys. No cloud. No "Translate" button.

![FR → EN, live as you type](assets/demo-fr-en.png)

![EN → FR](assets/demo-en-fr.png)

## Features

- **Live as-you-type** — a debounced input (~450 ms after you pause) streams the
  translation token by token. There is no button to press.
- **Bidirectional, auto-detected** — the source language (French or English) is
  detected automatically and shown in the direction badge; a swap button lets you
  force the direction.
- **Bring your own model** — any OpenAI-compatible local backend works. Toggle
  between LM Studio (`:1234`) and Ollama (`:11434`); the model dropdown is populated
  live from the backend's `/v1/models`.
- **Clean cancellation** — every keystroke aborts the in-flight request and
  re-translates the current text, so streams never overlap or show stale output.
- **Zero frontend build** — one HTML page, vanilla JS, served by FastAPI.

## Requirements

- Python 3.11+
- A local OpenAI-compatible backend, either:
  - **LM Studio** running on `:1234` with a model loaded, or
  - **Ollama** running on `:11434`.
- A capable instruction/translation model. Tested with `google/gemma-3-4b`
  (default) and the dedicated `lemon-mint_-_gemma-2b-translation-v0.103`.

## Quick start

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m uvicorn app.main:app --port 8000
```

Open <http://localhost:8000>, pick a backend and model, then just type. The
translation streams into the right-hand pane as you write.

## How it works

```
Browser (single HTML page + vanilla JS)
   │  POST /translate  { text, endpoint, model, source? }
   │  ← text/event-stream  (meta → token … → done)
FastAPI server
   │  detect source language (FR/EN heuristic)
   │  build a translation prompt
   │  → httpx async stream → {backend}/v1/chat/completions  (stream: true)
   └  relay each token delta to the browser as an SSE event
```

Both LM Studio and Ollama expose the same OpenAI-compatible surface
(`/v1/models`, `/v1/chat/completions` with `stream: true`), so the server treats
them identically — only the base URL differs.

### Project layout

```
app/
  config.py    backend endpoints + defaults (env-overridable)
  detect.py    FR/EN language detection (pure)
  prompts.py   translation prompt builder (pure)
  llm.py       async client: list_models + stream_translate (SSE)
  main.py      FastAPI routes: /  /models  /translate
static/
  index.html   single-page UI + streaming client
tests/         unit tests for every module
```

## Configuration

All values are overridable via environment variables:

| Variable | Default | Meaning |
|----------|---------|---------|
| `LMSTUDIO_URL` | `http://localhost:1234/v1` | LM Studio base URL |
| `OLLAMA_URL` | `http://localhost:11434/v1` | Ollama base URL |
| `DEFAULT_ENDPOINT` | `lmstudio` | Backend selected on load |
| `DEFAULT_MODEL` | `google/gemma-3-4b` | Default model |

## Testing

```bash
.venv/bin/pytest -v
```

The suite covers language detection, the prompt builder, the streaming client
(against a mocked transport), and the FastAPI routes.

## License

MIT
