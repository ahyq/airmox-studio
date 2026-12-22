import time

from fastapi.testclient import TestClient

from app.config import settings
from app.main import app


def test_register_model_dataset_and_key_flow(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "database_path", tmp_path / "airmox.db")
    monkeypatch.setattr(settings, "data_dir", tmp_path / "data")
    monkeypatch.setattr(settings, "checkpoint_dir", tmp_path / "checkpoints")
    monkeypatch.setattr(settings, "upload_dir", tmp_path / "uploads")
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.checkpoint_dir.mkdir(parents=True, exist_ok=True)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)

    with TestClient(app) as client:
        response = client.post("/auth/register", json={"email": "tester@example.com", "password": "long-test-password-123"})
        assert response.status_code == 200

        model = client.post("/api/models", json={
            "name": "Test GPT", "description": "smoke test", "d_model": 64,
            "n_layers": 2, "n_heads": 4, "block_size": 64,
        })
        assert model.status_code == 200, model.text
        model_id = model.json()["id"]

        dataset_content = ("هذه مجموعة بيانات اختبارية للتدريب. " * 150).encode("utf-8")
        upload = client.post("/api/datasets", files={"file": ("corpus.txt", dataset_content, "text/plain")})
        assert upload.status_code == 200, upload.text

        key = client.post("/api/keys", json={"name": "Test key", "model_id": model_id, "purpose": "telegram"})
        assert key.status_code == 200, key.text
        raw_key = key.json()["api_key"]
        assert raw_key.startswith("airmx_live_")
        assert key.json()["purpose"] == "telegram"

        verified = client.get("/v1/keys/verify", headers={"Authorization": f"Bearer {raw_key}"})
        assert verified.status_code == 200
        assert verified.json()["valid"] is True

        job = client.post("/api/training/start", json={
            "model_id": model_id,
            "dataset_id": upload.json()["id"],
            "target_tokens": 1024,
            "batch_size": 2,
            "learning_rate": 0.0003,
            "checkpoint_every": 10,
        })
        assert job.status_code == 200, job.text
        job_id = job.json()["id"]
        deadline = time.time() + 15
        current = None
        while time.time() < deadline:
            current = client.get(f"/api/jobs/{job_id}")
            assert current.status_code == 200
            if current.json()["status"] in {"completed", "failed", "stopped"}:
                break
            time.sleep(0.2)
        assert current is not None and current.json()["status"] == "completed", current.text if current else "missing job"

        completion = client.post("/v1/chat/completions", headers={"Authorization": f"Bearer {raw_key}"}, json={
            "prompt": "user: مرحباً\nassistant:", "max_tokens": 4, "top_k": 10,
        })
        assert completion.status_code == 200, completion.text
        assert completion.json()["choices"][0]["message"]["role"] == "assistant"

        revoked = client.delete(f"/api/keys/{key.json()['id']}")
        assert revoked.status_code == 200
        rejected = client.get("/v1/keys/verify", headers={"Authorization": f"Bearer {raw_key}"})
        assert rejected.status_code == 401
