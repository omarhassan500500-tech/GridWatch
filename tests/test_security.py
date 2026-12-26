import pytest
from unittest.mock import patch
from sqlalchemy import inspect, text
from app import create_app, db


@pytest.fixture(scope="module")
def app():
    application = create_app()
    application.config["TESTING"] = True
    return application


@pytest.fixture
def client(app):
    return app.test_client()


def test_delete_requires_post(client):
    response = client.get("/readings/delete/1")
    assert response.status_code == 405


def test_delete_requires_origin(client):
    with patch.object(db, "get_or_404") as lookup:
        response = client.post("/readings/delete/1")
        assert response.status_code == 403
        lookup.assert_not_called()


def test_billed_reading_locked(client):
    with patch("app.routes.readings.is_billed", return_value=True), \
         patch.object(db, "get_or_404"), \
         patch.object(db.session, "delete") as delete, \
         patch.object(db.session, "commit") as commit:

        response = client.post(
            "/readings/delete/1",
            headers={"Origin": "http://localhost"}
        )

        assert response.status_code == 302
        assert "locked" in response.location
        delete.assert_not_called()
        commit.assert_not_called()


def test_ai_access_control(client):
    response = client.get(
        "/ai-assistant",
        environ_overrides={"REMOTE_ADDR": "192.0.2.1"}
    )
    assert response.status_code == 403


def test_export_access_control(client):
    response = client.get(
        "/reports/export/household/csv",
        environ_overrides={"REMOTE_ADDR": "192.0.2.1"}
    )
    assert response.status_code == 403


def test_invalid_export_table(client):
    response = client.get("/reports/export/unknown/csv")
    assert response.status_code == 404


def test_invalid_export_format(client):
    response = client.get("/reports/export/bill/xml")
    assert response.status_code == 404


def test_database_connection(app):
    with app.app_context():
        result = db.session.execute(text("SELECT 1"))
        assert result.scalar() == 1


def test_reading_meter_relationship(app):
    with app.app_context():
        keys = inspect(db.engine).get_foreign_keys("reading")
        assert any(
            "meter_id" in key["constrained_columns"]
            and key["referred_table"] == "meter"
            for key in keys
        )


def test_bill_meter_relationship(app):
    with app.app_context():
        keys = inspect(db.engine).get_foreign_keys("bill")
        assert any(
            "meter_id" in key["constrained_columns"]
            and key["referred_table"] == "meter"
            for key in keys
        )
