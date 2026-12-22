from __future__ import annotations

import hashlib
import hmac
import secrets
import uuid
from typing import Any

from fastapi import HTTPException, Request, status

from .db import db_session, row_to_dict, utcnow


def new_id() -> str:
    return str(uuid.uuid4())


def hash_password(password: str) -> str:
    if len(password) < 10:
        raise ValueError("كلمة المرور يجب أن تتكون من 10 أحرف على الأقل.")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return f"pbkdf2_sha256$310000${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algo, rounds, salt_hex, digest_hex = encoded.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        computed = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt_hex), int(rounds)
        )
        return hmac.compare_digest(computed.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def issue_api_key() -> str:
    # Entropy comes from Python's cryptographic system RNG. Display only once.
    return "airmx_live_" + secrets.token_urlsafe(36)


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def current_user(request: Request) -> dict[str, Any]:
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="سجّل الدخول أولاً.")
    with db_session() as db:
        user = row_to_dict(db.execute("SELECT id,email,created_at FROM users WHERE id=?", (user_id,)).fetchone())
    if not user:
        request.session.clear()
        raise HTTPException(status_code=401, detail="انتهت الجلسة. سجّل الدخول مجدداً.")
    return user


def require_api_key(authorization: str | None) -> dict[str, Any]:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="أرسل المفتاح في Authorization: Bearer <key>.")
    raw_key = authorization.split(" ", 1)[1].strip()
    if not raw_key.startswith("airmx_live_"):
        raise HTTPException(status_code=401, detail="صيغة مفتاح Airmox غير صحيحة.")
    digest = hash_api_key(raw_key)
    with db_session() as db:
        row = db.execute(
            """SELECT k.id AS key_id,k.user_id,k.model_id,k.name,k.prefix,m.name AS model_name,
                      m.status AS model_status
               FROM api_keys k JOIN models m ON m.id=k.model_id
               WHERE k.key_hash=? AND k.revoked_at IS NULL""",
            (digest,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="المفتاح غير صحيح أو تم إلغاؤه.")
        db.execute("UPDATE api_keys SET last_used_at=? WHERE id=?", (utcnow(), row["key_id"]))
        return dict(row)
