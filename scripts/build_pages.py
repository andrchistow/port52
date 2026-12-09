#!/usr/bin/env python3
"""Build the GitHub Pages bundle from backend/frontend.

Source of truth: backend/frontend.
Output: docs/ (served by GitHub Pages).

The forum's app.js expects an absolute API origin on Pages, while the local
backend serves the same app from the API origin. We keep that difference in one
place and inject it during the build.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "backend" / "frontend"
TARGET = ROOT / "docs"
DEFAULT_API_ORIGIN = os.getenv("P52_PUBLIC_API_ORIGIN", "https://port52.freesrv.com")

SKIP = {"__pycache__", ".venv", ".DS_Store"}


def copy_frontend() -> None:
    TARGET.mkdir(parents=True, exist_ok=True)
    for item in SOURCE.iterdir():
        if item.name in SKIP:
            continue
        destination = TARGET / item.name
        if item.is_dir():
            shutil.copytree(item, destination, dirs_exist_ok=True, ignore=shutil.ignore_patterns(*SKIP))
        else:
            shutil.copy2(item, destination)


def inject_api_origin(origin: str) -> None:
    app_js = TARGET / "app.js"
    text = app_js.read_text(encoding="utf-8")
    text, count = re.subn(
        r'const API_BASE_URL = "[^"]*";',
        f'const API_BASE_URL = "{origin}";',
        text,
        count=1,
    )
    if count != 1:
        raise SystemExit("Не найден API_BASE_URL в docs/app.js")
    app_js.write_text(text, encoding="utf-8")

    config_js = TARGET / "learning" / "js" / "config.js"
    config_text = config_js.read_text(encoding="utf-8")
    config_text, count = re.subn(
        r'https://port52\.freesrv\.com',
        origin,
        config_text,
        count=1,
    )
    if count != 1:
        raise SystemExit("Не найден API origin в docs/learning/js/config.js")
    config_js.write_text(config_text, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--origin", default=DEFAULT_API_ORIGIN)
    args = parser.parse_args()

    copy_frontend()
    inject_api_origin(args.origin.rstrip("/"))
    print(f"docs/ обновлён из backend/frontend; API origin: {args.origin.rstrip('/')}")


if __name__ == "__main__":
    main()
