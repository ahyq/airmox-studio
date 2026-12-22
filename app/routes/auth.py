from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from ..config import settings
from ..db import db_session, row_to_dict, utcnow
from ..schemas import AuthPayload
from ..security import hash_password, new_id, verify_password

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register")
def register(payload: AuthPayload, request: Request):
    if not settings.allow_registration:
        raise HTTPException(status_code=403, detail="التسجيل الجديد متوقف حالياً.")
    try:
        password_hash = hash_password(payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    user_id = new_id()
    try:
        with db_session() as db:
            db.execute(
                "INSERT INTO users(id,email,password_hash,created_at) VALUES(?,?,?,?)",
                (user_id, payload.email, password_hash, utcnow()),
            )
    except Exception as exc:
        if "UNIQUE" in str(exc).upper():
            raise HTTPException(status_code=409, detail="هذا البريد مسجل بالفعل.") from exc
        raise
    request.session.clear()
    request.session["user_id"] = user_id
    return {"ok": True, "message": "تم إنشاء الحساب."}


@router.post("/login")
def login(payload: AuthPayload, request: Request):
    with db_session() as db:
        user = row_to_dict(db.execute("SELECT * FROM users WHERE email=?", (payload.email,)).fetchone())
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="البريد أو كلمة المرور غير صحيحة.")
    request.session.clear()
    request.session["user_id"] = user["id"]
    return {"ok": True, "message": "تم تسجيل الدخول."}


@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return {"ok": True}


@router.get("/me")
def me(request: Request):
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="غير مسجل الدخول.")
    with db_session() as db:
        user = row_to_dict(db.execute("SELECT id,email,created_at FROM users WHERE id=?", (user_id,)).fetchone())
    if not user:
        raise HTTPException(status_code=401, detail="غير مسجل الدخول.")
    return user
