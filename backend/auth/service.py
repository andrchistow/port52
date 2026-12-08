import sqlite3

from auth import repository
from auth.schemas import AuthOut, LoginIn, ProfileIn, RegisterIn, UserOut
from auth.security import (
    hash_password,
    new_token,
    utcnow,
    verify_password,
)


class AuthError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _user(row) -> dict:
    return {
        "id": row["public_id"],
        "email": row["email"],
        "display_name": row["display_name"],
        "role": row["role"],
        "timezone": row["timezone"],
    }


def _issue(connection: sqlite3.Connection, user_id: int) -> dict:
    raw_token = new_token()
    session = repository.create_session(connection, user_id=user_id, raw_token=raw_token)
    return {"access_token": raw_token, "expires_at": session["expires_at"]}


def register(connection: sqlite3.Connection, payload: RegisterIn) -> dict:
    try:
        row = repository.create_user(
            connection,
            email=payload.email,
            display_name=payload.display_name,
            password_hash=hash_password(payload.password),
            timezone=payload.timezone,
        )
    except sqlite3.IntegrityError as exc:
        raise AuthError("EMAIL_TAKEN", "Пользователь с таким email уже существует", 409) from exc

    issued = _issue(connection, row["id"])
    return {
        "user": _user(row),
        "access_token": issued["access_token"],
        "token_type": "Bearer",
        "expires_at": issued["expires_at"],
    }


def login(connection: sqlite3.Connection, payload: LoginIn) -> dict:
    row = repository.get_user_by_email(connection, payload.email)
    if row is None or not verify_password(row["password_hash"], payload.password):
        raise AuthError("INVALID_CREDENTIALS", "Неверный email или пароль", 401)
    if row["status"] != "active":
        raise AuthError("ACCOUNT_BLOCKED", "Аккаунт заблокирован", 403)

    connection.execute(
        "UPDATE users SET last_login_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?",
        (row["id"],),
    )
    connection.commit()
    issued = _issue(connection, row["id"])
    return {
        "user": _user(row),
        "access_token": issued["access_token"],
        "token_type": "Bearer",
        "expires_at": issued["expires_at"],
    }


def me(connection: sqlite3.Connection, user: dict) -> dict:
    return {"user": user}


def refresh(connection: sqlite3.Connection, session: dict) -> dict:
    repository.revoke_session(connection, session["session_id"])
    issued = _issue(connection, session["user_id"])
    return {
        "access_token": issued["access_token"],
        "token_type": "Bearer",
        "expires_at": issued["expires_at"],
    }


def logout(connection: sqlite3.Connection, session: dict) -> None:
    repository.revoke_session(connection, session["session_id"])


def update_profile(connection: sqlite3.Connection, user: dict, payload: ProfileIn) -> dict:
    row = repository.update_profile(
        connection,
        user_id=user["user_id"],
        display_name=payload.display_name,
        timezone=payload.timezone,
    )
    return {"user": _user(row)}


def ensure_valid_session(session) -> None:
    if session is None:
        raise AuthError("UNAUTHENTICATED", "Требуется вход", 401)
    if session["session_revoked_at"] is not None:
        raise AuthError("SESSION_REVOKED", "Сессия завершена", 401)
    expires_at = session["session_expires_at"]
    now = utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    if expires_at <= now:
        raise AuthError("SESSION_EXPIRED", "Сессия истекла", 401)
    if session["status"] != "active":
        raise AuthError("ACCOUNT_BLOCKED", "Аккаунт заблокирован", 403)
