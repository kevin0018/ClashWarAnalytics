# ClashWarAnalytics

ClashWarAnalytics is a Python pipeline for Clash of Clans Clan War League analytics. It processes one or more clans, calculates attack/defense contribution, writes each completed CWL into a native Google Sheets tab, and can be launched remotely from Telegram.

## Features

* Multi-clan CWL processing from the Supercell API.
* Completion check based on all league rounds for the clan being present and ended.
* One Google Sheets tab per clan/CWL event, for example `MainClan 2026-06-03`.
* Native Google Sheets updates that only touch the generated CWL tab and leave manual sheets intact.
* Telegram notifications plus a polling bot with `/cwl` and `/status`.
* Optional migration script for importing the old `CWL_History.xlsx` into Google Sheets.

## Setup

1. Create and activate a virtual environment.

    ```bash
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    ```

2. Create a Google service account, share the target Google Sheet with the service account email as editor, and place `service_account.json` in the repo root.

3. Create `.env` from `.env.example`.

    ```ini
    COC_API_TOKEN=your_jwt_token_here
    CLAN_TAGS=#TAG1,#TAG2
    GOOGLE_SPREADSHEET_ID=your_google_sheet_id
    SERVICE_ACCOUNT_FILE=service_account.json
    REPORT_TIMEZONE=Europe/Madrid
    TELEGRAM_BOT_TOKEN=12345:YourToken
    TELEGRAM_CHAT_ID=123456789
    ```

## Usage

Run the pipeline manually:

```bash
python3 main.py
```

Import the old XLSX history into the native Google Sheet:

```bash
python3 scripts/migrate_xlsx_to_sheets.py --xlsx CWL_History.xlsx
```

If the old XLSX must be downloaded from Drive first, configure `GOOGLE_DRIVE_FILE_ID` and run:

```bash
python3 scripts/migrate_xlsx_to_sheets.py --download-from-drive
```

Run the Telegram bot locally:

```bash
python3 bot.py
```

Telegram commands:

* `/cwl` starts a CWL generation run if one is not already running.
* `/status` returns the latest run status from `runtime/status.json`.

## VPS systemd

Copy `deploy/clashwar-bot.service` to `/etc/systemd/system/clashwar-bot.service`, adjust `User`, `WorkingDirectory`, and `ExecStart`, then run:

```bash
sudo systemctl daemon-reload
sudo systemctl enable clashwar-bot
sudo systemctl start clashwar-bot
sudo systemctl status clashwar-bot
```

## Architecture

* `src/pipeline.py`: reusable CWL pipeline used by CLI and Telegram.
* `src/report/sheets.py`: native Google Sheets writer.
* `src/report/table.py`: shared report table mapping and sheet name helpers.
* `bot.py`: Telegram polling bot.
* `scripts/migrate_xlsx_to_sheets.py`: one-time XLSX history migration.
