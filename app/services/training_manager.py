from __future__ import annotations

import json
import threading
import uuid
from pathlib import Path

from ..config import settings
from ..db import db_session, utcnow
from training.engine import train_job

_threads: dict[str, threading.Thread] = {}
_events: dict[str, threading.Event] = {}
_manager_lock = threading.Lock()


def checkpoint_for(user_id: str, model_id: str) -> Path:
    return settings.checkpoint_dir / user_id / model_id / "latest.pt"


def _update_progress(job_id: str, model_id: str, tokens: int, step: int, target: int, loss, state: str):
    with db_session() as db:
        db.execute(
            "UPDATE jobs SET tokens_seen=?,step=?,loss=? WHERE id=?",
            (tokens, step, loss, job_id),
        )
        if state in {"completed", "stopped"}:
            db.execute("UPDATE jobs SET status=?,finished_at=? WHERE id=?", (state, utcnow(), job_id))
            db.execute("UPDATE models SET status=? WHERE id=?", ("ready" if state == "completed" else "paused", model_id))


def _worker(job: dict, model: dict, dataset: dict, stop_event: threading.Event):
    job_id = job["id"]
    model_id = model["id"]
    path = checkpoint_for(job["user_id"], model_id)
    try:
        with db_session() as db:
            db.execute("UPDATE jobs SET status='running',started_at=? WHERE id=?", (utcnow(), job_id))
            db.execute("UPDATE models SET status='training' WHERE id=?", (model_id,))
        result = train_job(
            dataset_path=dataset["file_path"],
            checkpoint_path=str(path),
            model_config=json.loads(model["config_json"]),
            training_config=json.loads(job["config_json"]),
            target_tokens=int(job["target_tokens"]),
            initial_tokens=int(job["tokens_seen"]),
            stop_event=stop_event,
            progress=lambda tokens, step, target, loss, state: _update_progress(
                job_id, model_id, tokens, step, target, loss, state
            ),
            device_request=settings.default_device,
        )
        with db_session() as db:
            db.execute(
                "UPDATE jobs SET status=?,tokens_seen=?,step=?,loss=?,checkpoint_path=?,finished_at=? WHERE id=?",
                (result["status"], result["tokens_seen"], result["step"], result["loss"], str(path), utcnow(), job_id),
            )
            db.execute("UPDATE models SET status=? WHERE id=?", ("ready" if result["status"] == "completed" else "paused", model_id))
    except Exception as exc:
        with db_session() as db:
            db.execute("UPDATE jobs SET status='failed',error=?,finished_at=? WHERE id=?", (str(exc)[:1500], utcnow(), job_id))
            db.execute("UPDATE models SET status='error' WHERE id=?", (model_id,))
    finally:
        with _manager_lock:
            _threads.pop(job_id, None)
            _events.pop(job_id, None)


def start_job(job: dict, model: dict, dataset: dict) -> None:
    with _manager_lock:
        if any(thread.is_alive() for thread in _threads.values()):
            raise RuntimeError("هذا الإصدار يشغّل مهمة تدريب واحدة في الوقت نفسه.")
        event = threading.Event()
        thread = threading.Thread(target=_worker, args=(job, model, dataset, event), daemon=True)
        _threads[job["id"]] = thread
        _events[job["id"]] = event
        thread.start()


def request_stop(job_id: str) -> bool:
    with _manager_lock:
        event = _events.get(job_id)
        if event is None:
            return False
        event.set()
        return True
