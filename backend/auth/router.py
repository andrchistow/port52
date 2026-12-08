from fastapi import APIRouter, Depends, HTTPException

from auth import service
from auth.dependencies import get_current_session, get_current_user
from auth.schemas import LoginIn, ProfileIn, RegisterIn
from db.connection import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _error(exc: service.AuthError) -> HTTPException:
    return HTTPException(
        status_code=exc.status_code,
        detail={"code": exc.code, "message": exc.message},
    )


@router.post("/register", status_code=201)
def register(payload: RegisterIn, connection=Depends(get_db)) -> dict:
    try:
        return service.register(connection, payload)
    except service.AuthError as exc:
        raise _error(exc) from exc


@router.post("/login")
def login(payload: LoginIn, connection=Depends(get_db)) -> dict:
    try:
        return service.login(connection, payload)
    except service.AuthError as exc:
        raise _error(exc) from exc


@router.post("/demo")
def demo_login(connection=Depends(get_db)) -> dict:
    """Одноразовый вход для показа на хакатоне; сбрасывает прогресс демо."""
    import config
    from learning.seed import ensure_demo_user, reset_demo_progress

    if not config.DEMO_ACCOUNT:
        raise HTTPException(status_code=404, detail={"code": "DEMO_DISABLED", "message": "Демо отключено"})
    ensure_demo_user()
    reset_demo_progress()
    try:
        return service.login(
            connection,
            LoginIn(email=config.DEMO_EMAIL, password=config.DEMO_PASSWORD),
        )
    except service.AuthError as exc:
        raise _error(exc) from exc


@router.post("/refresh")
def refresh(
    connection=Depends(get_db),
    session=Depends(get_current_session),
) -> dict:
    return service.refresh(connection, session)


@router.post("/logout", status_code=204)
def logout(
    connection=Depends(get_db),
    session=Depends(get_current_session),
) -> None:
    service.logout(connection, session)


def _public_user(user: dict) -> dict:
    return {
        "id": user["public_id"],
        "email": user["email"],
        "display_name": user["display_name"],
        "role": user["role"],
        "timezone": user["timezone"],
    }


@router.get("/me")
def me(user=Depends(get_current_user)) -> dict:
    return {"user": _public_user(user)}


@router.patch("/me")
def update_me(
    payload: ProfileIn,
    connection=Depends(get_db),
    user=Depends(get_current_user),
) -> dict:
    return service.update_profile(connection, user, payload)
