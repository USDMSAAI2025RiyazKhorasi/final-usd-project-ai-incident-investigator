import pytest
from fastapi.testclient import TestClient

import backend.app as backend_app
from backend.store import InvestigationStore


def test_sqlite_records_survive_store_restart(tmp_path):
    database = tmp_path / "investigations.db"
    url = f"sqlite:///{database.as_posix()}"
    first = InvestigationStore(url)
    original = {"id": "inv-1", "status": "awaiting_approval", "trace": [{"kind": "decision"}]}
    first.save("inv-1", original)

    restarted = InvestigationStore(url)

    assert restarted.get("inv-1") == original
    assert restarted.list() == [original]
    assert restarted.backend == "sqlite"


def test_sqlite_store_updates_existing_investigation(tmp_path):
    store = InvestigationStore(f"sqlite:///{(tmp_path / 'investigations.db').as_posix()}")
    store.save("inv-1", {"id": "inv-1", "status": "investigating"})
    store.save("inv-1", {"id": "inv-1", "status": "closed"})

    assert store.get("inv-1") == {"id": "inv-1", "status": "closed"}
    assert len(store.list()) == 1


def test_store_rejects_unsupported_database_url():
    with pytest.raises(ValueError, match="INVESTIGATOR_DATABASE_URL"):
        InvestigationStore("mysql://localhost/incidents")


def test_backend_marks_pending_approvals_interrupted_after_restart(monkeypatch, tmp_path):
    store = InvestigationStore(f"sqlite:///{(tmp_path / 'api.db').as_posix()}")
    store.save("inv-pending", {
        "id": "inv-pending",
        "status": "awaiting_approval",
        "key": "snapshot|sc-061",
        "created": "2026-11-25T10:00:00+00:00",
        "markdown": "Preliminary report",
    })
    monkeypatch.setattr(backend_app, "STORE", store)

    with TestClient(backend_app.app) as client:
        response = client.get("/investigations/inv-pending")
        listing = client.get("/investigations")

    assert response.status_code == 200
    assert response.json()["status"] == "interrupted"
    assert "API restarted" in response.json()["error"]
    assert listing.json()[0]["status"] == "interrupted"
