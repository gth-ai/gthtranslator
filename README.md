# gthtranslator

Real-time FR↔EN translation, streamed token by token, powered by a local
OpenAI-compatible backend (LMStudio or Ollama).

## Run

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m uvicorn app.main:app --port 8000
```

Open http://localhost:8000. Pick a backend and model, then just type — the
translation updates live (DeepL-style) shortly after you pause, streamed token
by token. No button to press. Each new keystroke cancels the in-flight stream
and re-translates the whole current text.

## Requirements

- LMStudio (`:1234`) with a model loaded, or Ollama (`:11434`) running.
- Default model: `google/gemma-3-4b`. The dedicated
  `lemon-mint_-_gemma-2b-translation-v0.103` model is also a good test target.

## Test

```bash
.venv/bin/pytest -v
```
