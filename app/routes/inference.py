from __future__ import annotations

import time
import uuid
from pathlib import Path

from fastapi import APIRouter, Header, HTTPException

from ..config import settings
from ..db import db_session, json_load, row_to_dict
from ..schemas import ChatPayload
from ..security import require_api_key

router = APIRouter(prefix="/v1", tags=["model API"])


def _load_model(user_id: str, model_id: str):
    try:
        import torch
        from training.model import TinyGPT
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="PyTorch غير مثبت على الخادم.") from exc
    checkpoint = settings.checkpoint_dir / user_id / model_id / "latest.pt"
    if not checkpoint.is_file():
        raise HTTPException(status_code=409, detail="لا يوجد checkpoint بعد. ابدأ التدريب أولاً.")
    with db_session() as db:
        model_row = row_to_dict(db.execute("SELECT config_json,name FROM models WHERE id=? AND user_id=?", (model_id, user_id)).fetchone())
    if not model_row:
        raise HTTPException(status_code=404, detail="النموذج غير موجود.")
    config = json_load(model_row["config_json"], {})
    device = "cuda" if torch.cuda.is_available() else "cpu"
    try:
        saved = torch.load(checkpoint, map_location=device, weights_only=True)
        model = TinyGPT(**config).to(device)
        model.load_state_dict(saved["model_state"])
        model.eval()
        return model, device, int(saved.get("tokens_seen", 0)), model_row["name"]
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"تعذر تحميل checkpoint: {exc}") from exc


@router.get("/keys/verify")
def verify_key(authorization: str | None = Header(default=None)):
    key = require_api_key(authorization)
    return {"valid": True, "model_id": key["model_id"], "model": key["model_name"], "status": key["model_status"]}


@router.get("/models")
def api_models(authorization: str | None = Header(default=None)):
    key = require_api_key(authorization)
    return {"object": "list", "data": [{"id": key["model_id"], "object": "model", "owned_by": key["user_id"], "name": key["model_name"]}]}


@router.post("/chat/completions")
def chat_completions(payload: ChatPayload, authorization: str | None = Header(default=None)):
    key = require_api_key(authorization)
    if payload.model and payload.model not in {key["model_id"], key["model_name"]}:
        raise HTTPException(status_code=403, detail="المفتاح غير مربوط بهذا النموذج.")
    prompt = payload.prompt or ""
    if payload.messages:
        parts = []
        for message in payload.messages:
            role = str(message.get("role", "user"))[:20]
            content = str(message.get("content", ""))[:20_000]
            parts.append(f"\n{role}: {content}")
        prompt = "\n".join(parts) + "\nassistant:"
    if not prompt.strip():
        raise HTTPException(status_code=422, detail="أرسل prompt أو messages.")
    max_tokens = min(payload.max_tokens, settings.max_generation_tokens)
    model, device, tokens_seen, model_name = _load_model(key["user_id"], key["model_id"])
    import torch
    from training.tokenizer import ByteTokenizer

    tokenizer = ByteTokenizer()
    encoded = tokenizer.encode(prompt)
    block_size = model.config["block_size"]
    start_ids = encoded[-block_size:] or [10]
    input_ids = torch.tensor([start_ids], dtype=torch.long, device=device)
    original_length = input_ids.size(1)
    try:
        with torch.inference_mode():
            output = model.generate(
                input_ids,
                max_new_tokens=max_tokens,
                temperature=payload.temperature,
                top_k=payload.top_k,
            )
        new_tokens = output[0, original_length:].detach().cpu().tolist()
        answer = tokenizer.decode(new_tokens)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"فشل التوليد: {exc}") from exc
    created = int(time.time())
    return {
        "id": "chatcmpl-" + uuid.uuid4().hex[:20],
        "object": "chat.completion",
        "created": created,
        "model": key["model_id"],
        "choices": [{"index": 0, "message": {"role": "assistant", "content": answer}, "finish_reason": "length"}],
        "usage": {"prompt_tokens": len(encoded), "completion_tokens": len(new_tokens), "total_tokens": len(encoded) + len(new_tokens)},
        "airmox": {"model_name": model_name, "trained_byte_tokens": tokens_seen, "tokenizer": "utf-8-byte-v1"},
    }
