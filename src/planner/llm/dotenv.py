"""Minimal .env loader (no dependency). Real environment variables always win."""
from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def load_dotenv(paths: list[Path] | None = None) -> None:
    for path in paths or [Path.cwd() / ".env", PROJECT_ROOT / ".env"]:
        if not path.is_file():
            continue
        for line in path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.removeprefix("export ").partition("=")
            key, value = key.strip(), value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
