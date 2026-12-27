import requests

from src.config import Config
from src.redaction import http_diagnostic, redact


def send_telegram_message(message: str):
    """Sends a message to the Telegram chat configured in .env."""
    token = Config.TELEGRAM_BOT_TOKEN
    chat_id = Config.TELEGRAM_CHAT_ID

    if not token or not chat_id:
        print("[WARN] Telegram not configured. Message omitted.")
        return

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": redact(message),
        "parse_mode": "HTML",
    }

    try:
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == 200:
            print("[INFO] Telegram notification sent.")
        else:
            print(f"[ERROR] Failed to send to Telegram: HTTP {response.status_code}")
    except Exception as e:
        print(f"[ERROR] Error connecting to Telegram: {http_diagnostic(e)}")
