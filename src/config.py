import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Central configuration class."""

    API_TOKEN = os.getenv("COC_API_TOKEN")
    CLAN_TAGS = [tag.strip() for tag in os.getenv("CLAN_TAGS", "").split(",") if tag.strip()]
    GOOGLE_DRIVE_FILE_ID = os.getenv("GOOGLE_DRIVE_FILE_ID")
    GOOGLE_SPREADSHEET_ID = os.getenv("GOOGLE_SPREADSHEET_ID")
    EXCEL_FILENAME = os.getenv("EXCEL_FILENAME", "CWL_History.xlsx")
    SERVICE_ACCOUNT_FILE = os.getenv("SERVICE_ACCOUNT_FILE", "service_account.json")
    REPORT_TIMEZONE = os.getenv("REPORT_TIMEZONE", "Europe/Madrid")
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
    RUNTIME_STATUS_FILE = os.getenv("RUNTIME_STATUS_FILE", "runtime/status.json")
    TELEGRAM_POLL_TIMEOUT = int(os.getenv("TELEGRAM_POLL_TIMEOUT", "45"))

    # Supercell API v1 Base URL
    BASE_URL = "https://api.clashofclans.com/v1"

    # Validation at startup
    if not API_TOKEN:
        raise ValueError("FATAL ERROR: COC_API_TOKEN not found in .env file.")

    if not CLAN_TAGS:
        raise ValueError("FATAL ERROR: CLAN_TAGS not found in .env file.")

    # Standard headers for all requests
    HEADERS = {
        "Authorization": f"Bearer {API_TOKEN}",
        "Accept": "application/json"
    }
