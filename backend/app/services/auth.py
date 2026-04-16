from __future__ import annotations

import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from app.database import get_connection


TOKEN_TTL_HOURS = 24


def _hash_password(password: str, salt: str) -> str:
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120000)
    return digest.hex()


def create_password_hash(password: str) -> str:
    salt = secrets.token_hex(16)
    return f"{salt}${_hash_password(password, salt)}"


def verify_password(password: str, stored_hash: str) -> bool:
    if not stored_hash or "$" not in stored_hash:
        return False
    salt, digest = stored_hash.split("$", 1)
    return _hash_password(password, salt) == digest


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def register_user(name: str, email: str, password: str) -> dict:
    conn = get_connection()
    try:
        exists = conn.execute("SELECT id FROM users WHERE email = ?", (email.lower(),)).fetchone()
        if exists:
            raise HTTPException(status_code=409, detail="Email already registered")

        password_hash = create_password_hash(password)
        conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name.strip(), email.lower(), password_hash),
        )
        conn.commit()
        user_id = conn.execute("SELECT id FROM users WHERE email = ?", (email.lower(),)).fetchone()["id"]
    finally:
        conn.close()

    return {"id": user_id, "name": name.strip(), "email": email.lower()}


def create_token(user_id: int) -> dict:
    token = secrets.token_urlsafe(32)
    token_hash = _token_hash(token)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=TOKEN_TTL_HOURS)

    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO auth_tokens (user_id, token_hash, expires_at) VALUES (?, ?, ?)",
            (user_id, token_hash, expires_at.isoformat()),
        )
        conn.commit()
    finally:
        conn.close()

    return {"access_token": token, "token_type": "bearer", "expires_at": expires_at.isoformat()}


def login_user(email: str, password: str) -> dict:
    conn = get_connection()
    try:
        user = conn.execute(
            "SELECT id, name, email, password_hash FROM users WHERE email = ?",
            (email.lower(),),
        ).fetchone()
    finally:
        conn.close()

    if not user or not verify_password(password, user["password_hash"] or ""):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_token(int(user["id"]))
    return {
        "user": {"id": int(user["id"]), "name": user["name"], "email": user["email"]},
        **token,
    }


def create_demo_token() -> dict:
    return create_token(1)


def require_user_id_from_token(auth_header: str | None) -> int:
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = auth_header.replace("Bearer ", "", 1).strip()
    if not token:
        raise HTTPException(status_code=401, detail="Invalid bearer token")

    token_hash = _token_hash(token)
    now = datetime.now(timezone.utc)

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT user_id, expires_at FROM auth_tokens WHERE token_hash = ?",
            (token_hash,),
        ).fetchone()
    finally:
        conn.close()

    if not row:
        raise HTTPException(status_code=401, detail="Token not recognized")

    expires_at = datetime.fromisoformat(row["expires_at"])
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < now:
        raise HTTPException(status_code=401, detail="Token expired")

    return int(row["user_id"])
