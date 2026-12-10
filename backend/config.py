import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", str(BASE_DIR / "posts.sqlite3")))

ENV = os.getenv("P52_ENV", "dev")
AUTH_MODE = os.getenv("P52_AUTH_MODE", "bearer")
SESSION_TTL_HOURS = int(os.getenv("P52_SESSION_TTL_HOURS", "12"))
DEV_AUTH = os.getenv("P52_DEV_AUTH", "0") == "1"

_allowed = os.getenv(
    "P52_ALLOWED_ORIGINS",
    "http://localhost:8000,http://127.0.0.1:8000,http://localhost:8001,http://localhost:8010,http://127.0.0.1:8010,https://andrchistow.github.io,https://port52.freesrv.com",
)
ALLOWED_ORIGINS = [origin.strip() for origin in _allowed.split(",") if origin.strip()]
ALLOWED_ORIGIN_REGEX = os.getenv("P52_ALLOWED_ORIGIN_REGEX", r"https://([a-z0-9-]+\.)?github\.io")

LOG_LEVEL = os.getenv("P52_LOG_LEVEL", "info")

# Демо-аккаунт для хакатона. Отключить в проде: P52_DEMO_ACCOUNT=0.
DEMO_ACCOUNT = os.getenv("P52_DEMO_ACCOUNT", "1") == "1"
DEMO_EMAIL = os.getenv("P52_DEMO_EMAIL", "demo@port52.local")
DEMO_PASSWORD = os.getenv("P52_DEMO_PASSWORD", "demo12345")
DEMO_NAME = os.getenv("P52_DEMO_NAME", "Демо-студент")

# Argon2 parameters. Tests can lower them via env to keep the suite fast.
ARGON2_TIME_COST = int(os.getenv("P52_ARGON2_TIME_COST", "3"))
ARGON2_MEMORY_COST = int(os.getenv("P52_ARGON2_MEMORY_COST", "65536"))
ARGON2_PARALLELISM = int(os.getenv("P52_ARGON2_PARALLELISM", "4"))
