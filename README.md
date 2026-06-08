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
