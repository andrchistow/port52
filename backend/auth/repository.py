import sqlite3

from auth.security import new_public_id, session_expiry, token_hash


def create_user(
    connection: sqlite3.Connection,
    *,
    email: str,
    display_name: str,
    password_hash: str,
    timezone: str,
) -> sqlite3.Row:
    public_id = new_public_id("usr")
    cursor = connection.execute(
        """
        INSERT INTO users(public_id, email, display_name, password_hash, timezone)
        VALUES(?, ?, ?, ?, ?)
        """,
        (public_id, email, display_name, password_hash, timezone),
    )
    connection.commit()
    return connection.execute("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone()


def get_user_by_email(connection: sqlite3.Connection, email: str) -> sqlite3.Row | None:
    return connection.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()


def get_user_by_id(connection: sqlite3.Connection, user_id: int) -> sqlite3.Row | None:
    return connection.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def create_session(connection: sqlite3.Connection, *, user_id: int, raw_token: str) -> sqlite3.Row:
    session_id = new_public_id("ses")
    expires_at = session_expiry()
    connection.execute(
        """
        INSERT INTO sessions(id, token_hash, auth_method, user_id, expires_at)
        VALUES(?, ?, 'bearer', ?, ?)
        """,
        (session_id, token_hash(raw_token), user_id, expires_at),
    )
    connection.commit()
    return connection.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()


def get_session_by_token(connection: sqlite3.Connection, raw_token: str) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT s.id AS session_id, s.expires_at AS session_expires_at,
               s.revoked_at AS session_revoked_at, s.auth_method,
               u.id AS user_id, u.public_id, u.email, u.display_name, u.role,
               u.timezone, u.locale, u.status
        FROM sessions s
        JOIN users u ON u.id = s.user_id
        WHERE s.token_hash = ?
        """,
        (token_hash(raw_token),),
    ).fetchone()


def revoke_session(connection: sqlite3.Connection, session_id: str) -> None:
    connection.execute(
        "UPDATE sessions SET revoked_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?",
        (session_id,),
    )
    connection.commit()


def touch_session(connection: sqlite3.Connection, session_id: str) -> None:
    connection.execute(
        "UPDATE sessions SET last_seen_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?",
        (session_id,),
    )
    connection.commit()


def update_profile(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    display_name: str | None,
    timezone: str | None,
) -> sqlite3.Row:
    if display_name is not None:
        connection.execute("UPDATE users SET display_name = ? WHERE id = ?", (display_name, user_id))
    if timezone is not None:
        connection.execute("UPDATE users SET timezone = ? WHERE id = ?", (timezone, user_id))
    connection.execute(
        "UPDATE users SET updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?",
        (user_id,),
    )
    connection.commit()
    return connection.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
