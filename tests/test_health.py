"""Exercise the health-only HTTP surface in-process."""

from fastapi.testclient import TestClient

from guardrails.api.app import create_app


def test_health_runs_after_sqlite_startup() -> None:
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "stage": "scaffold", "execution_enabled": False}


def test_api_surface_is_read_only_and_local() -> None:
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        assert client.post("/health").status_code == 405
        for path in ("/docs", "/openapi.json", "/runs", "/tools"):
            assert client.get(path).status_code == 404
        assert client.get("/health", headers={"host": "invalid"}).status_code == 400
