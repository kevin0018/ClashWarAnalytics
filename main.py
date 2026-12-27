import html
import sys

from src.notifications import send_telegram_message
from src.pipeline import run_pipeline
from src.redaction import safe_error
from src.runtime_state import mark_error, mark_finished, mark_running


def main():
    triggered_by = "cli"
    try:
        mark_running(triggered_by)
        result = run_pipeline(triggered_by=triggered_by)
        mark_finished(result)
        send_telegram_message(result.summary_html())
        print(result.summary_text())
        return 0 if result.ok else 1
    except Exception as exc:
        error = safe_error(exc)
        mark_error(triggered_by, error)
        send_telegram_message(f"<b>CWL Pipeline Error</b>\n\n{html.escape(error)}")
        print(f"[ERROR] {error}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
