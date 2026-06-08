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

    if req.source is not None and req.source not in ("fr", "en"):
        raise HTTPException(status_code=400, detail="Unknown source language")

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
