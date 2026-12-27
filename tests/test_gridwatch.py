import csv
import io
from datetime import datetime, timedelta, timezone
import pytest
from app import create_app
from app.routes.bills import calculate_bill


@pytest.fixture(scope="module")
def client():
    app = create_app()
    app.config.update(TESTING=True)
    return app.test_client()


@pytest.mark.parametrize("path", [
    "/", "/households", "/meters", "/readings", "/tariffs",
    "/bills", "/reports", "/ai-assistant",
])
def test_pages(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert b"GridWatch" in response.data


@pytest.mark.parametrize("table,pk", [
    ("household", "household_id"), ("meter", "meter_id"),
    ("reading", "reading_id"), ("tariff", "tariff_id"),
    ("tariff_rate", "rate_id"), ("bill", "bill_id"),
])
def test_exports(client, table, pk):
    url = f"/reports/export/{table}/"
    a = client.get(url + "csv")
    b = client.get(url + "json")
    assert a.status_code == b.status_code == 200
    assert a.mimetype == "text/csv" and b.is_json
    rows = csv.DictReader(io.StringIO(a.get_data(as_text=True)))
    assert pk in rows.fieldnames
    data = b.get_json()
    assert isinstance(data, list)
    assert [r[pk] for r in rows] == [str(r[pk]) for r in data]


@pytest.mark.parametrize("suffix", ["unknown/json", "bill/xml"])
def test_invalid_export(client, suffix):
    assert client.get("/reports/export/" + suffix).status_code == 404


@pytest.mark.parametrize("path", ["/ai-assistant", "/reports/export/bill/json"])
def test_local_only(client, path):
    response = client.get(path, environ_overrides={"REMOTE_ADDR": "192.0.2.1"})
    assert response.status_code == 403


def test_invalid_period():
    now = datetime.now(timezone.utc)
    with pytest.raises(ValueError, match="End time"):
        calculate_bill(None, now, now)


def test_future_period():
    now = datetime.now(timezone.utc)
    with pytest.raises(ValueError, match="future"):
        calculate_bill(None, now, now + timedelta(hours=1))


def test_health_ready(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["database"] == "connected"


def test_health_failure(client, monkeypatch):
    monkeypatch.setattr("app.monitoring.database_ready", lambda db: False)
    assert client.get("/health").status_code == 503


def test_monitor_dashboard(client):
    assert client.get("/reports").status_code == 200
    page = client.get("/monitoring")
    assert page.status_code == 200
    assert b"/reports" in page.data
    assert b"Connected" in page.data


def test_monitor_error_privacy(client):
    from pathlib import Path
    assert client.get("/hidden-sample-path?q=hidden-sample-query").status_code == 404
    page = client.get("/monitoring")
    handler = client.application.extensions["gridwatch_monitor"].handlers[0]
    log = Path(handler.baseFilename).read_text(encoding="utf-8")
    assert "status=404" in log and "duration_ms=" in log
    assert b"404" in page.data
    for value in ("hidden-sample-path", "hidden-sample-query"):
        assert value not in log and value.encode() not in page.data
