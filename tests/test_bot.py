import os
import threading
import unittest
from unittest.mock import patch

os.environ.setdefault("COC_API_TOKEN", "token")
os.environ.setdefault("CLAN_TAGS", "#AAA")
os.environ.setdefault("GOOGLE_SPREADSHEET_ID", "sheet")
os.environ.setdefault("TELEGRAM_BOT_TOKEN", "bot-token")
os.environ.setdefault("TELEGRAM_CHAT_ID", "123")

from bot import TelegramBotRunner


class BotTests(unittest.TestCase):
    def make_runner(self):
        runner = TelegramBotRunner.__new__(TelegramBotRunner)
        runner.allowed_chat_id = "123"
        runner.pipeline_lock = threading.Lock()
        return runner

    @patch("bot.send_telegram_message")
    def test_unauthorized_chat_is_ignored(self, send_message):
        runner = self.make_runner()
        runner.handle_update({"message": {"chat": {"id": 999}, "text": "/status"}})
        send_message.assert_not_called()

    @patch("bot.send_telegram_message")
    def test_status_command_sends_last_status(self, send_message):
        runner = self.make_runner()
        with patch("bot.load_status", return_value={"state": "finished", "updated_at": "now", "last_result": {"generated": ["Clan"], "skipped": [], "failed": [], "errors": []}}):
            runner.handle_update({"message": {"chat": {"id": 123}, "text": "/status"}})
        send_message.assert_called_once()
        self.assertIn("Clan", send_message.call_args.args[0])

    @patch("bot.send_telegram_message")
    def test_cwl_command_rejects_concurrent_run(self, send_message):
        runner = self.make_runner()
        runner.pipeline_lock.acquire()
        try:
            runner.handle_cwl()
        finally:
            runner.pipeline_lock.release()
        send_message.assert_called_once()
        self.assertIn("en curso", send_message.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
