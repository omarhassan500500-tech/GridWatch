"""Local GridWatch monitoring. Store route patterns only, never request data."""
from collections import deque
from datetime import datetime, timezone
from logging import Formatter, Logger, INFO
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
from threading import Lock
from time import perf_counter

from flask import g, got_request_exception, render_template, request
from sqlalchemy import text


def database_ready(db):
    try:
        with db.engine.connect() as connection:
            return connection.execute(text("SELECT 1")).scalar() == 1
    except Exception:
        return False


def init_monitoring(app, db):
    folder = Path(os.getenv("GRIDWATCH_LOG_DIR") or Path(app.root_path).parent / "logs")
    folder.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(folder / "gridwatch.log", maxBytes=2_000_000,
                                 backupCount=4, encoding="utf-8")
    handler.setFormatter(Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger = Logger("gridwatch", INFO)
    logger.addHandler(handler)
    app.extensions["gridwatch_monitor"] = logger
    logger.info("GridWatch monitoring started")
    recent = deque(maxlen=100)
    lock = Lock()

    @app.before_request
    def start_timer():
        g.monitor_started = perf_counter()

    def record_exception(sender, exception, **kwargs):
        g.monitor_error = type(exception).__name__

    got_request_exception.connect(record_exception, app, weak=False)

    @app.after_request
    def log_response(response):
        endpoint = request.endpoint
        if endpoint == "monitoring":
            response.headers["Cache-Control"] = "no-store"
        if endpoint in ("static", "monitoring", "health") and response.status_code < 400:
            return response
        elapsed = round((perf_counter() - getattr(g, "monitor_started", perf_counter())) * 1000, 2)
        code = response.status_code
        route = request.url_rule.rule if request.url_rule else "(unmatched)"
        method = request.method if request.method in ("GET","POST","DELETE","PUT","PATCH","OPTIONS","HEAD") else "OTHER"
        error = getattr(g, "monitor_error", "")
        entry = (datetime.now(timezone.utc).strftime("%H:%M:%S"), method, route, code, elapsed, error)
        with lock:
            recent.appendleft(entry)
        write = logger.error if code >= 500 else logger.warning if code >= 400 else logger.info
        write("%s %s status=%d duration_ms=%.2f %s", method, route, code, elapsed, error)
        return response

    @app.get("/health")
    def health():
        ok = database_ready(db)
        return {"status": "healthy" if ok else "unavailable",
                "database": "connected" if ok else "unavailable"}, 200 if ok else 503

    @app.get("/monitoring")
    def monitoring():
        if request.host.split(":")[0] not in ("localhost", "127.0.0.1"):
            return "Local monitoring only", 403
        with lock:
            rows = list(recent)
        return render_template("monitoring.html", rows=rows, ready=database_ready(db),
                               errors=sum(row[3] >= 400 for row in rows),
                               average=round(sum(row[4] for row in rows) / len(rows), 2) if rows else None)
