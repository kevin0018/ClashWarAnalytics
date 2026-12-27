"""Read-only, same-origin CWL dashboard. No ETL configuration or clients needed."""

import argparse
import os
import re
import sqlite3
from pathlib import Path
from typing import Optional

import uvicorn
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from src.history import DEFAULT_DATABASE, read_history
from src.insights import summarize


DIST = Path(__file__).parent / "frontend" / "dist"


def public_sheet_url():
    """Only opt in to a Google Sheets viewer. Never infer visibility from the ETL target."""
    url = os.getenv("CWL_PUBLIC_SHEET_URL", "").strip()
    if not url:
        return None
    if not re.fullmatch(r"https://docs\.google\.com/spreadsheets/d/(?:[A-Za-z0-9_-]+/htmlview|e/[A-Za-z0-9_-]+/pubhtml)", url):
        raise ValueError("CWL_PUBLIC_SHEET_URL must be a Google Sheets htmlview or pubhtml URL without parameters.")
    return url


def create_app(database, dist=DIST):
    sheet_url = public_sheet_url()
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        origin = request.headers.get("origin")
        if origin and origin != str(request.base_url).rstrip("/"):
            return PlainTextResponse("Forbidden", status_code=403)
        if request.headers.get("sec-fetch-site") == "cross-site":
            return PlainTextResponse("Forbidden", status_code=403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"
        )
        return response

    @app.get("/api/history")
    def history(clan: Optional[str] = None, season: Optional[str] = None,
                event: Optional[str] = None, latest: bool = False, size: int = Query(15, ge=1, le=30)):
        try:
            clans = read_history(database) if Path(database).exists() else []
        except sqlite3.Error:
            raise HTTPException(503, "No se pudo leer el histórico.") from None
        if not clans:
            return {"clans": [], "rounds": [], "players": [], "public_sheet_url": sheet_url}
        current = next((item for item in clans if item["tag"] == clan), None) if clan else clans[0]
        if current is None:
            raise HTTPException(404, "Clan desconocido.")
        wars = current["wars"]
        seasons = sorted({w["season"] for w in wars}, reverse=True)
        if season:
            wars = [w for w in wars if w["season"] == season]
        events = sorted({w["event"] for w in wars}, reverse=True)
        if latest and events:
            event = events[0]
        if event:
            wars = [w for w in wars if w["event"] == event]
        if not wars:
            raise HTTPException(404, "No hay guerras para este período.")
        return {
            "clans": [{"tag": c["tag"], "name": c["name"]} for c in clans],
            "seasons": seasons, "events": events, "public_sheet_url": sheet_url,
            **summarize(current, wars, size),
        }

    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True))
    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", default=os.environ.get("CWL_HISTORY_DB", DEFAULT_DATABASE))
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not (DIST / "index.html").is_file():
        parser.error("Build the UI first: cd frontend && npm ci && npm run build")
    uvicorn.run(create_app(args.database), host="127.0.0.1", port=args.port, proxy_headers=False)
