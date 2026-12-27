# ClashWarAnalytics

ClashWarAnalytics is a Python pipeline for Clash of Clans Clan War League analytics. It processes one or more clans, calculates attack/defense contribution, writes each completed CWL into a native Google Sheets tab, and can be launched remotely from Telegram.

## Features

* Multi-clan CWL processing from the Supercell API.
* Completion check based on all league rounds for the clan being present and ended.
* One Google Sheets tab per clan/CWL event, for example `MainClan 2026-06-03`.
* Native Google Sheets updates that only touch the generated CWL tab and leave manual sheets intact.
* Telegram notifications plus a polling bot with `/cwl` and `/status`.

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

## Local history and lineup dashboard

The CLI and Telegram worker save started rounds to SQLite on each run when the event start is known. Sheets still requires a complete CWL. A storage failure logs a warning and Sheets still runs. The dashboard reads the last snapshot. Run the pipeline again to update pending attacks or finalize a war. There is no import from existing sheets.

SQLite defaults to `runtime/history.sqlite3`. Set `CWL_HISTORY_DB` to a custom path or an empty string to disable archiving. Keep the database outside the web root and restrict access to the account running the ETL. A clan tag and war tag identify a war. Refreshing a war replaces its player rows in one transaction, so reruns and name changes do not inflate totals. Player tags distinguish identical names. The season comes from the league group, and the same start date used in Sheets separates events in the same month.

### Try it without credentials

Use Python 3.12 and Node 22.12+ from the repository root. The dashboard reads SQLite directly without importing ETL configuration. It does not need a Supercell token, Google account, Telegram, or a running bot.

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
npm ci --prefix frontend
npm run build --prefix frontend
python -m examples.demo
python dashboard.py --database runtime/demo.sqlite3
```

Open [the local dashboard](http://127.0.0.1:8765/). The demo creates a separate file once and refuses to overwrite it. For the ETL archive use `python dashboard.py`. If you customized the path in the ETL's `.env`, pass `--database PATH` or export `CWL_HISTORY_DB` in the shell. Use `--port` to change the loopback port. Refresh after a pipeline run. For frontend development run `npm run watch --prefix frontend` in another terminal and reload the page after edits.

* The dashboard follows your system theme by default. Choose light, dark or system in the header. The browser remembers the choice on this origin. The shaded star counts show the share of each player’s attacks with that result.
* The latest event opens first. Sort by column or expand a player for round details. The clan row aggregates all players in the selected period, including players hidden by search or lineup filters.
* Attack and defense averages use distinct counts. Total average is stars per attack minus stars conceded per defense. Net balance is stars earned minus stars conceded. A player without defenses has no comparable balance or total average. Missing values appear as N/D. Historical databases retain their original rows, with new metrics available after refreshing the corresponding wars.
* Filter by clan, season and event, then search by player name or tag. The heatmap distinguishes zero stars, pending attacks (Pend.), missed attacks (×) and rounds on the bench (–). Only players listed in the war can miss attacks. CWL defaults to one opportunity per member when the API omits the allowance.
* Choose 1–30 places. The suggestion considers members of the most recently archived roster who used at least one attack in the selected period. It ranks total stars divided by used plus missed attacks, excluding pending attacks. For example, 3 stars and one miss across two opportunities score 1.50. Ties favor more attacks used, higher average destruction, then ascending player tag. Fewer eligible players leave open places. Check sample size and current availability before choosing a lineup. Defense is informational.
* Run `python -m unittest discover -s tests -v` for offline regression tests and `npm run build --prefix frontend` for TypeScript checks and the Vue build.

### Optional link to a public report

To show **Ver Excel**, set `CWL_PUBLIC_SHEET_URL` in the dashboard process environment before starting the server. Use a public Google Sheets URL ending in `/d/e/<publication-id>/pubhtml` or `/d/<spreadsheet-id>/htmlview`, without parameters or fragments. Leave it unset to hide the link. The dashboard never reads `GOOGLE_SPREADSHEET_ID` or the ETL's `.env` file.

The viewer URL is visible to anyone who can access the dashboard. Verify anonymous read access and the file's sharing permissions before enabling it. An HTML view hides editing controls but does not restrict permissions on the underlying file.

### Future private VPS deployment

The current server binds to 127.0.0.1 only. It has no login and trusts local users. FastAPI serves the built Vue assets and read-only `/api/history` from the same origin. Do not expose the port or a Vite server to the network.

For a future deployment, reserve a dedicated DuckDNS hostname and terminate HTTPS with a free ACME certificate at a reverse proxy such as Caddy or Nginx. Require authentication on **every** route, including API and static files, before forwarding to the loopback service. Use a private network or an access allowlist as an additional restriction. Keep SQLite and all ETL credentials outside the served directory. Run the viewer under a separate account with read-only database access.

Before enabling that host, explicitly allow its exact hostname and HTTPS origin in the app, and accept forwarded headers only from the trusted local proxy. Keep cross-origin access disabled. Verify that unauthenticated requests to both the page and API are denied, authenticated requests work on one HTTPS origin, and the upstream port is unreachable externally. No DNS, VPS changes or paid infrastructure are needed for local use.
