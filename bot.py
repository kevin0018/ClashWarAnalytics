import html
import threading
import time
from typing import Optional

import requests

from src.config import Config
from src.notifications import send_telegram_message
from src.pipeline import run_pipeline
from src.redaction import http_diagnostic, redact, safe_error
from src.runtime_state import load_status, mark_error, mark_finished, mark_running


class TelegramBotRunner:
    def __init__(self):
        if not Config.TELEGRAM_BOT_TOKEN:
            raise ValueError("TELEGRAM_BOT_TOKEN no esta configurado en .env")
        if not Config.TELEGRAM_CHAT_ID:
            raise ValueError("TELEGRAM_CHAT_ID no esta configurado en .env")

        self.base_url = f"https://api.telegram.org/bot{Config.TELEGRAM_BOT_TOKEN}"
        self.allowed_chat_id = str(Config.TELEGRAM_CHAT_ID)
        self.offset: Optional[int] = None
        self.pipeline_lock = threading.Lock()

    def run_forever(self):
        print("[BOT] Telegram polling started.")
        while True:
            try:
                for update in self.get_updates():
                    self.handle_update(update)
            except Exception as exc:
                print(f"[BOT] Polling error: {http_diagnostic(exc)}")
                time.sleep(5)

    def get_updates(self):
        payload = {
            "timeout": Config.TELEGRAM_POLL_TIMEOUT,
            "allowed_updates": ["message"],
        }
        if self.offset is not None:
            payload["offset"] = self.offset

        response = requests.get(f"{self.base_url}/getUpdates", params=payload, timeout=Config.TELEGRAM_POLL_TIMEOUT + 10)
        response.raise_for_status()
        updates = response.json().get("result", [])

        for update in updates:
            self.offset = update["update_id"] + 1
        return updates

    def handle_update(self, update: dict):
        message = update.get("message") or {}
        chat = message.get("chat") or {}
        chat_id = str(chat.get("id"))
        text = (message.get("text") or "").strip()

        if chat_id != self.allowed_chat_id:
            print(f"[BOT] Ignoring unauthorized chat: {chat_id}")
            return

        command = text.split()[0].split("@")[0].lower() if text else ""
        if command == "/cwl":
            self.handle_cwl()
        elif command == "/status":
            self.handle_status()
        elif command in ("/start", "/help"):
            send_telegram_message("Comandos disponibles:\n/cwl - lanzar reporte CWL\n/status - ver ultima ejecucion")

    def handle_cwl(self):
        if not self.pipeline_lock.acquire(blocking=False):
            send_telegram_message("Ya hay una generacion CWL en curso. Usa /status para revisar el estado.")
            return

        thread = threading.Thread(target=self._run_pipeline_thread, daemon=True)
        thread.start()
        send_telegram_message("Generacion CWL iniciada.")

    def _run_pipeline_thread(self):
        triggered_by = "telegram"
        try:
            mark_running(triggered_by)
            result = run_pipeline(triggered_by=triggered_by)
            mark_finished(result)
            send_telegram_message(result.summary_html())
        except Exception as exc:
            error = safe_error(exc)
            mark_error(triggered_by, error)
            send_telegram_message(f"<b>CWL Pipeline Error</b>\n\n{html.escape(error)}")
        finally:
            self.pipeline_lock.release()

    def handle_status(self):
        status = load_status()
        state = status.get("state", "unknown")
        updated_at = status.get("updated_at", "")
        result = status.get("last_result") or {}

        generated = ", ".join(result.get("generated", [])) or "None"
        skipped = ", ".join(result.get("skipped", [])) or "None"
        failed = ", ".join(result.get("failed", [])) or "None"
        errors = "; ".join(result.get("errors", [])) or "None"

        details = (
            f"State: {state}\n"
            f"Updated: {updated_at}\n"
            f"Generated: {generated}\n"
            f"Skipped: {skipped}\n"
            f"Failed: {failed}\n"
            f"Errors: {errors}"
        )
        send_telegram_message(f"<b>CWL Status</b>\n\n{html.escape(redact(details))}")


def main():
    TelegramBotRunner().run_forever()


if __name__ == "__main__":
    main()
