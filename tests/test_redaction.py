import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
from urllib.parse import quote

import requests
from googleapiclient.errors import HttpError
from httplib2 import Response

os.environ.setdefault("COC_API_TOKEN", "test-coc")
os.environ.setdefault("CLAN_TAGS", "#AAA")

import main
from bot import TelegramBotRunner
from src.api.client import CoCClient
from src.config import Config
from src.notifications import send_telegram_message
from src.pipeline import run_pipeline
from src.runtime_state import mark_finished, mark_running


TOKEN = "123456:fictional-token"
URL = f"https://api.telegram.org/bot{TOKEN}/getUpdates"


@patch.object(Config, "TELEGRAM_CHAT_ID", "123")
@patch.object(Config, "TELEGRAM_BOT_TOKEN", TOKEN)
class RedactionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "status.json"
        status = patch.object(Config, "RUNTIME_STATUS_FILE", str(self.path))
        status.start()
        self.addCleanup(status.stop)
        self.logs = io.StringIO()
        capture = redirect_stdout(self.logs)
        capture.__enter__()
        self.addCleanup(capture.__exit__, None, None, None)

    def assert_safe(self, value):
        for secret in (TOKEN, quote(TOKEN), "private-body", "previous-token", "test-coc-secret"):
            self.assertNotIn(secret, value)

    def test_polling_retries_with_safe_diagnostics(self):
        response = requests.Response()
        response.status_code = 401
        response.url = URL
        with patch("bot.requests.get", return_value=response), patch("bot.time.sleep", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                TelegramBotRunner().run_forever()
        self.assert_safe(self.logs.getvalue())
        self.assertIn("401", self.logs.getvalue())

    def test_send_omits_response_body_and_connection_details(self):
        with patch("src.notifications.requests.post") as post:
            post.return_value.status_code = 429
            post.return_value.text = f"private-body {URL}"
            send_telegram_message("hello")
            post.side_effect = requests.ConnectionError(f"private-body {URL}")
            send_telegram_message("hello")
        self.assert_safe(self.logs.getvalue())
        self.assertIn("429", self.logs.getvalue())
        self.assertIn("ConnectionError", self.logs.getvalue())

    def test_coc_failure_omits_request_details(self):
        with patch("src.api.client.requests.get", side_effect=requests.HTTPError(f"private-body {URL}")):
            self.assertIsNone(CoCClient().get_clan_info("#TEST"))
        self.assert_safe(self.logs.getvalue())
        self.assertIn("HTTPError", self.logs.getvalue())

    def test_successful_send_preserves_html_and_filters_tokens(self):
        with patch("src.notifications.requests.post") as post:
            post.return_value.status_code = 200
            send_telegram_message(f"<b>OK</b> {TOKEN}")
        payload = post.call_args.kwargs["json"]
        self.assertEqual(payload["text"], "<b>OK</b> [REDACTED]")
        self.assertEqual(payload["parse_mode"], "HTML")

    def test_encoded_token_and_previous_bot_path_are_removed_from_status(self):
        encoded = quote(TOKEN, safe="").replace("%3A", "%3a")
        previous = quote("/bot98765:previous-token/getUpdates", safe="")
        self.path.write_text('{"last_result":{"errors":["' + encoded + '", "' + previous + '"]}}')
        with patch("bot.send_telegram_message") as send:
            TelegramBotRunner().handle_update({"message": {"chat": {"id": 123}, "text": "/status"}})
        mark_running("cli")
        for value in (send.call_args.args[0], self.path.read_text()):
            self.assertNotIn("fictional-token", value)
            self.assertNotIn("previous-token", value)
            self.assertIn("[REDACTED]", value)

    def test_sheets_http_error_keeps_only_error_type_and_status(self):
        error = HttpError(Response({"status": "403"}), b'{"error":{"message":"private-body"}}',
                          uri="https://sheets.googleapis.com/v4/spreadsheets/private-id")
        with patch("src.pipeline.GoogleSheetsReporter", side_effect=error), patch("main.send_telegram_message") as send:
            self.assertEqual(main.main(), 1)
        for value in (self.logs.getvalue(), self.path.read_text(), send.call_args.args[0]):
            self.assertNotIn("private-id", value)
            self.assertNotIn("private-body", value)
            self.assertIn("HttpError (HTTP 403)", value)

    def test_cli_and_bot_errors_are_safe(self):
        error = RuntimeError(f"{URL} {quote(TOKEN)} <failed> & retry")
        for module in ("main", "bot"):
            with patch(module + ".run_pipeline", side_effect=error), patch(module + ".send_telegram_message") as send:
                if module == "main":
                    self.assertEqual(main.main(), 1)
                else:
                    runner = TelegramBotRunner()
                    runner.pipeline_lock.acquire()
                    runner._run_pipeline_thread()
                    self.assertFalse(runner.pipeline_lock.locked())
                self.assert_safe(self.path.read_text())
                self.assert_safe(self.logs.getvalue())
                self.assert_safe(send.call_args.args[0])
                self.assertIn("&lt;failed&gt; &amp; retry", send.call_args.args[0])

    @patch.object(Config, "CLAN_TAGS", ["#TEST"])
    @patch.object(Config, "API_TOKEN", "test-coc-secret")
    def test_clan_failure_is_safe_before_serialization(self):
        with patch("src.pipeline.process_clan", side_effect=ValueError(f"{URL} test-coc-secret")):
            result = run_pipeline(client=object(), reporter=object())
        self.assertFalse(result.ok)
        mark_finished(result)
        for value in (str(result), result.summary_html(), result.summary_text(), self.path.read_text(), self.logs.getvalue()):
            self.assert_safe(value)

    def test_status_redacts_previous_runs_and_escapes_markup(self):
        self.path.write_text('{"last_result":{"errors":["https://api.telegram.org/bot123:previous-token/sendMessage <err>"]}}')
        with patch("bot.send_telegram_message") as send:
            TelegramBotRunner().handle_status()
        self.assert_safe(send.call_args.args[0])
        self.assertIn("&lt;err&gt;", send.call_args.args[0])
        mark_running("cli")
        self.assert_safe(self.path.read_text())
