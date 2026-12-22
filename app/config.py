from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


def _path(name: str, default: str) -> Path:
    value = Path(os.getenv(name, default))
    return value if value.is_absolute() else (ROOT_DIR / value).resolve()


@dataclass
class Settings:
    secret_key: str = os.getenv(
        "AIRM0X_SECRET_KEY", "dev-only-change-this-secret-before-deployment"
    )
    database_path: Path = _path("AIRM0X_DATABASE", "./data/airmox.db")
    data_dir: Path = _path("AIRM0X_DATA_DIR", "./data")
    checkpoint_dir: Path = _path("AIRM0X_CHECKPOINT_DIR", "./checkpoints")
    upload_dir: Path = _path("AIRM0X_UPLOAD_DIR", "./uploads")
    max_upload_mb: int = int(os.getenv("AIRM0X_MAX_UPLOAD_MB", "50"))
    cookie_secure: bool = os.getenv("AIRM0X_COOKIE_SECURE", "0").lower() in {"1", "true", "yes"}
    allow_registration: bool = os.getenv("AIRM0X_ALLOW_REGISTRATION", "1").lower() in {"1", "true", "yes"}
    default_device: str = os.getenv("AIRM0X_DEFAULT_DEVICE", "auto")
    max_generation_tokens: int = int(os.getenv("AIRM0X_MAX_GENERATION_TOKENS", "512"))


settings = Settings()
for folder in (settings.database_path.parent, settings.data_dir, settings.checkpoint_dir, settings.upload_dir):
    folder.mkdir(parents=True, exist_ok=True)
