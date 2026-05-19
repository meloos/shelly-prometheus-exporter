from fastapi.testclient import TestClient

import main


client = TestClient(main.app)


def test_healthz():
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_root_has_links():
    response = client.get("/")

    assert response.status_code == 200
    payload = response.json()
    assert payload["metrics"] == "/metrics"
    assert payload["health"] == "/healthz"
