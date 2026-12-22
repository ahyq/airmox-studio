"""Minimal FastAPI proxy example. Install FastAPI + uvicorn + requests."""
from __future__ import annotations

import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from key import AirmoxConnection

app = FastAPI(title="Your App Backend")
connection = AirmoxConnection.from_environment()


class AskRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=6000)


@app.post("/ask")
def ask(payload: AskRequest):
    try:
        return {"answer": connection.ask(payload.prompt, max_tokens=160)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Upstream model request failed") from exc


@app.get("/health")
def health():
    try:
        return {"ok": connection.is_connected()}
    except Exception:
        return {"ok": False}
