from fastapi import Depends, HTTPException, Request

from auth import repository, service
from db.connection import get_db


def _token_from_request(request: Request) -> str | None:
    header = request.headers.get("Authorization", "")
    if not header.lower().startswith("bearer "):
        return None
    token = header[7:].strip()
    return token or None


def _error(code: str, message: str, status_code: int) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "message": message})


def _load_session(request: Request, connection):
    token = _token_from_request(request)
    if token is None:
        raise _error("UNAUTHENTICATED", "Требуется вход", 401)
    session = repository.get_session_by_token(connection, token)
    try:
        service.ensure_valid_session(session)
    except service.AuthError as exc:
        raise _error(exc.code, exc.message, exc.status_code) from exc
    repository.touch_session(connection, session["session_id"])
    return session


def get_current_session(request: Request, connection=Depends(get_db)):
    return _load_session(request, connection)


def get_current_user(session=Depends(get_current_session)) -> dict:
    return {
        "user_id": session["user_id"],
        "public_id": session["public_id"],
        "email": session["email"],
        "display_name": session["display_name"],
        "role": session["role"],
        "timezone": session["timezone"],
    }


def get_optional_user(request: Request, connection=Depends(get_db)) -> dict | None:
    token = _token_from_request(request)
    if token is None:
        return None
    session = repository.get_session_by_token(connection, token)
    if session is None:
        return None
    try:
        service.ensure_valid_session(session)
    except service.AuthError:
        return None
    repository.touch_session(connection, session["session_id"])
    return {
        "user_id": session["user_id"],
        "public_id": session["public_id"],
        "email": session["email"],
        "display_name": session["display_name"],
        "role": session["role"],
        "timezone": session["timezone"],
    }


def require_role(*roles: str):
    def dependency(user: dict = Depends(get_current_user)) -> dict:
        if roles and user["role"] not in roles:
            raise _error("FORBIDDEN", "Недостаточно прав", 403)
        return user

    return dependency
