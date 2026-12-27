"""Keep credentials and HTTP payloads out of operational diagnostics."""

import re
from urllib.parse import quote

import requests
from googleapiclient.errors import HttpError

from src.config import Config


def redact(text: str) -> str:
    # Old status files can contain a previous token, including in relative URLs.
    text = re.sub(r"(?i)((?:/|%2f)bot)\d+(?::|%3a)[\w-]+", r"\1[REDACTED]", text)
    for secret in (Config.TELEGRAM_BOT_TOKEN, Config.API_TOKEN):
        if secret:
            text = text.replace(secret, "[REDACTED]")
            encoded = quote(secret, safe="")
            if encoded != secret:
                # The separator may use either hex case, but the token itself is case-sensitive.
                pattern = re.escape(encoded).replace("%3A", "%3[aA]")
                text = re.sub(pattern, "[REDACTED]", text)
    return text


def http_diagnostic(exc: Exception) -> str:
    if isinstance(exc, HttpError):
        status = getattr(exc.resp, "status", None)
    else:
        status = getattr(getattr(exc, "response", None), "status_code", None)
    kind = type(exc).__name__
    return f"{kind} (HTTP {status})" if isinstance(status, int) else kind


def safe_error(exc: Exception) -> str:
    if isinstance(exc, (requests.RequestException, HttpError)):
        return http_diagnostic(exc)
    return redact(str(exc))
