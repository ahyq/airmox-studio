from __future__ import annotations

import json
import shutil
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, Request, UploadFile

from ..config import settings
from ..db import db_session, json_load, row_to_dict, utcnow
from ..schemas import KeyCreate, ModelCreate, TrainingStart
from ..security import current_user, hash_api_key, issue_api_key, new_id
from ..services.training_manager import request_stop, start_job
from training.dataset import SUPPORTED_EXTENSIONS
from training.model import count_parameters, TinyGPT

router = APIRouter(prefix="/api", tags=["workspace"])


def _owned_model(db, user_id: str, model_id: str):
    return row_to_dict(db.execute("SELECT * FROM models WHERE id=? AND user_id=?", (model_id, user_id)).fetchone())


def _owned_dataset(db, user_id: str, dataset_id: str):
    return row_to_dict(db.execute("SELECT * FROM datasets WHERE id=? AND user_id=?", (dataset_id, user_id)).fetchone())


@router.get("/dashboard")
def dashboard(request: Request):
    user = current_user(request)
    with db_session() as db:
        models = [dict(row) for row in db.execute("SELECT id,name,description,status,config_json,created_at,updated_at FROM models WHERE user_id=? ORDER BY created_at DESC", (user["id"],)).fetchall()]
        datasets = [dict(row) for row in db.execute("SELECT id,name,filename,bytes_count,created_at FROM datasets WHERE user_id=? ORDER BY created_at DESC", (user["id"],)).fetchall()]
        jobs = [dict(row) for row in db.execute("SELECT id,model_id,status,target_tokens,tokens_seen,step,loss,error,created_at,started_at,finished_at FROM jobs WHERE user_id=? ORDER BY created_at DESC LIMIT 10", (user["id"],)).fetchall()]
        keys = [dict(row) for row in db.execute("SELECT k.id,k.model_id,k.name,k.prefix,k.purpose,k.created_at,k.last_used_at,k.revoked_at,m.name AS model_name FROM api_keys k JOIN models m ON m.id=k.model_id WHERE k.user_id=? ORDER BY k.created_at DESC", (user["id"],)).fetchall()]
    for model in models:
        model["config"] = json_load(model.pop("config_json"), {})
    return {
        "user": user,
        "models": models,
        "datasets": datasets,
        "jobs": jobs,
        "keys": keys,
        "stats": {
            "models": len(models),
            "datasets": len(datasets),
            "active_jobs": sum(job["status"] == "running" for job in jobs),
            "keys": sum(not key["revoked_at"] for key in keys),
        },
    }


@router.get("/models")
def list_models(request: Request):
    user = current_user(request)
    with db_session() as db:
        rows = db.execute("SELECT * FROM models WHERE user_id=? ORDER BY created_at DESC", (user["id"],)).fetchall()
    return [{**dict(row), "config": json_load(row["config_json"], {})} for row in rows]


@router.post("/models")
def create_model(payload: ModelCreate, request: Request):
    user = current_user(request)
    config = {
        "vocab_size": 256,
        "d_model": payload.d_model,
        "n_layers": payload.n_layers,
        "n_heads": payload.n_heads,
        "block_size": payload.block_size,
        "dropout": 0.1,
    }
    model_id = new_id()
    now = utcnow()
    with db_session() as db:
        db.execute(
            "INSERT INTO models(id,user_id,name,description,status,config_json,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)",
            (model_id, user["id"], payload.name, payload.description, "created", json.dumps(config), now, now),
        )
    # Parameter count is calculated from the exact architecture before training.
    model = TinyGPT(**config)
    return {"id": model_id, "name": payload.name, "description": payload.description, "status": "created", "config": config, "parameters": count_parameters(model)}


@router.delete("/models/{model_id}")
def delete_model(model_id: str, request: Request):
    user = current_user(request)
    with db_session() as db:
        model = _owned_model(db, user["id"], model_id)
        if not model:
            raise HTTPException(status_code=404, detail="النموذج غير موجود.")
        if model["status"] == "training":
            raise HTTPException(status_code=409, detail="أوقف التدريب قبل حذف النموذج.")
        db.execute("DELETE FROM models WHERE id=? AND user_id=?", (model_id, user["id"]))
    shutil.rmtree(settings.checkpoint_dir / user["id"] / model_id, ignore_errors=True)
    return {"ok": True}


@router.get("/datasets")
def list_datasets(request: Request):
    user = current_user(request)
    with db_session() as db:
        rows = db.execute("SELECT id,name,filename,bytes_count,created_at FROM datasets WHERE user_id=? ORDER BY created_at DESC", (user["id"],)).fetchall()
    return [dict(row) for row in rows]


@router.post("/datasets")
async def upload_dataset(request: Request, file: UploadFile = File(...), name: str | None = None):
    user = current_user(request)
    filename = Path(file.filename or "dataset.txt").name
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise HTTPException(status_code=415, detail="امتدادات مسموحة: TXT, MD, CSV, JSONL, LOG.")
    content = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if not content:
        raise HTTPException(status_code=400, detail="الملف فارغ.")
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"الحد الأقصى للملف {settings.max_upload_mb} MB.")
    try:
        content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="يجب أن يكون الملف نصاً بترميز UTF-8.") from exc
    dataset_id = new_id()
    safe_dir = settings.data_dir / "users" / user["id"]
    safe_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{dataset_id}{extension}"
    path = safe_dir / stored_name
    path.write_bytes(content)
    display_name = (name or Path(filename).stem).strip()[:100] or "مجموعة بيانات"
    with db_session() as db:
        db.execute(
            "INSERT INTO datasets(id,user_id,name,filename,file_path,bytes_count,created_at) VALUES(?,?,?,?,?,?,?)",
            (dataset_id, user["id"], display_name, filename, str(path), len(content), utcnow()),
        )
    return {"id": dataset_id, "name": display_name, "filename": filename, "bytes_count": len(content)}


@router.delete("/datasets/{dataset_id}")
def delete_dataset(dataset_id: str, request: Request):
    user = current_user(request)
    with db_session() as db:
        dataset = _owned_dataset(db, user["id"], dataset_id)
        if not dataset:
            raise HTTPException(status_code=404, detail="مجموعة البيانات غير موجودة.")
        used = db.execute("SELECT COUNT(*) FROM jobs WHERE dataset_id=? AND status='running'", (dataset_id,)).fetchone()[0]
        if used:
            raise HTTPException(status_code=409, detail="لا يمكن حذف مجموعة بيانات مستخدمة في تدريب جارٍ.")
        db.execute("DELETE FROM datasets WHERE id=? AND user_id=?", (dataset_id, user["id"]))
    try:
        Path(dataset["file_path"]).unlink(missing_ok=True)
    except OSError:
        pass
    return {"ok": True}


@router.post("/keys")
def create_key(payload: KeyCreate, request: Request):
    user = current_user(request)
    raw_key = issue_api_key()
    key_id = new_id()
    with db_session() as db:
        model = _owned_model(db, user["id"], payload.model_id)
        if not model:
            raise HTTPException(status_code=404, detail="النموذج المحدد غير موجود.")
        db.execute(
            "INSERT INTO api_keys(id,user_id,model_id,name,prefix,purpose,key_hash,created_at) VALUES(?,?,?,?,?,?,?,?)",
            (key_id, user["id"], payload.model_id, payload.name.strip(), raw_key[:19], payload.purpose, hash_api_key(raw_key), utcnow()),
        )
    # The plaintext secret is returned only on creation. It cannot be retrieved later.
    return {"id": key_id, "name": payload.name.strip(), "prefix": raw_key[:19], "api_key": raw_key, "model_id": payload.model_id, "purpose": payload.purpose}


@router.delete("/keys/{key_id}")
def revoke_key(key_id: str, request: Request):
    user = current_user(request)
    with db_session() as db:
        row = db.execute("SELECT id FROM api_keys WHERE id=? AND user_id=?", (key_id, user["id"])).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="المفتاح غير موجود.")
        db.execute("UPDATE api_keys SET revoked_at=? WHERE id=?", (utcnow(), key_id))
    return {"ok": True}


@router.post("/training/start")
def begin_training(payload: TrainingStart, request: Request):
    user = current_user(request)
    with db_session() as db:
        model = _owned_model(db, user["id"], payload.model_id)
        dataset = _owned_dataset(db, user["id"], payload.dataset_id)
        if not model or not dataset:
            raise HTTPException(status_code=404, detail="النموذج أو مجموعة البيانات غير موجودة.")
        active = db.execute("SELECT id FROM jobs WHERE status='running' LIMIT 1").fetchone()
        if active:
            raise HTTPException(status_code=409, detail="هناك مهمة تدريب تعمل بالفعل في هذا الخادم.")
        if model["status"] == "training":
            raise HTTPException(status_code=409, detail="النموذج قيد التدريب بالفعل.")
        job_id = new_id()
        config = {
            "batch_size": payload.batch_size,
            "learning_rate": payload.learning_rate,
            "checkpoint_every": payload.checkpoint_every,
        }
        db.execute(
            "INSERT INTO jobs(id,user_id,model_id,dataset_id,status,target_tokens,config_json,created_at) VALUES(?,?,?,?,?,?,?,?)",
            (job_id, user["id"], payload.model_id, payload.dataset_id, "queued", payload.target_tokens, json.dumps(config), utcnow()),
        )
        job = row_to_dict(db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone())
    try:
        start_job(job, model, dataset)
    except RuntimeError as exc:
        with db_session() as db:
            db.execute("UPDATE jobs SET status='rejected',error=?,finished_at=? WHERE id=?", (str(exc), utcnow(), job_id))
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"id": job_id, "status": "running", "target_tokens": payload.target_tokens}


@router.post("/training/{job_id}/stop")
def stop_training(job_id: str, request: Request):
    user = current_user(request)
    with db_session() as db:
        job = row_to_dict(db.execute("SELECT * FROM jobs WHERE id=? AND user_id=?", (job_id, user["id"])).fetchone())
        if not job:
            raise HTTPException(status_code=404, detail="مهمة التدريب غير موجودة.")
        if job["status"] != "running":
            raise HTTPException(status_code=409, detail="مهمة التدريب ليست قيد التشغيل.")
    if not request_stop(job_id):
        raise HTTPException(status_code=409, detail="تعذر إيقاف المهمة؛ أعد تحميل حالة التدريب.")
    return {"ok": True, "message": "تم إرسال طلب الإيقاف. سيُحفظ checkpoint عند نقطة آمنة."}


@router.get("/jobs/{job_id}")
def job_status(job_id: str, request: Request):
    user = current_user(request)
    with db_session() as db:
        row = row_to_dict(db.execute("SELECT * FROM jobs WHERE id=? AND user_id=?", (job_id, user["id"])).fetchone())
    if not row:
        raise HTTPException(status_code=404, detail="مهمة التدريب غير موجودة.")
    row["config"] = json_load(row.pop("config_json"), {})
    return row
