import json
import os
from datetime import datetime
from typing import Optional

from src.config import Config
from src.redaction import redact


def _clean_status(value):
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        return [_clean_status(item) for item in value]
    if isinstance(value, dict):
        return {key: _clean_status(item) for key, item in value.items()}
    return value


def load_status(path: Optional[str] = None) -> dict:
    status_path = path or Config.RUNTIME_STATUS_FILE
    if not os.path.exists(status_path):
        return {
            "state": "never_run",
            "updated_at": "",
            "last_result": None,
        }

    with open(status_path, "r", encoding="utf-8") as fh:
        return _clean_status(json.load(fh))


def save_status(status: dict, path: Optional[str] = None):
    status_path = path or Config.RUNTIME_STATUS_FILE
    directory = os.path.dirname(status_path)
    if directory:
        os.makedirs(directory, exist_ok=True)

    status["updated_at"] = datetime.now().isoformat(timespec="seconds")
    with open(status_path, "w", encoding="utf-8") as fh:
        json.dump(_clean_status(status), fh, indent=2, ensure_ascii=False)


def mark_running(triggered_by: str):
    save_status(
        {
            "state": "running",
            "triggered_by": triggered_by,
            "last_result": load_status().get("last_result"),
        }
    )


def mark_finished(result):
    save_status(
        {
            "state": "finished" if result.ok else "failed",
            "triggered_by": result.triggered_by,
            "last_result": result.to_dict(),
        }
    )


def mark_error(triggered_by: str, error: str):
    save_status(
        {
            "state": "failed",
            "triggered_by": triggered_by,
            "last_result": {
                "triggered_by": triggered_by,
                "ok": False,
                "errors": [error],
            },
        }
    )
