from fastapi.testclient import TestClient

from src.api import routes
from src.api.server import create_app
from src.api.trace_service import TraceQueryService


AUTH_HEADERS = {"Authorization": "Bearer test-token"}


def test_trace_query_returns_authorized_matches(monkeypatch):
    service = TraceQueryService(
        [
            {"id": "trace-1", "workspace_id": "workspace-a", "status": "ok"},
            {
                "id": "trace-2",
                "workspace_id": "workspace-b",
                "status": "failed",
            },
        ]
    )
    monkeypatch.setattr(routes, "trace_service", service)

    client = TestClient(create_app())
    response = client.post(
        "/api/v2/traces/query",
        headers=AUTH_HEADERS,
        json={"filters": {"workspace_id": "workspace-a"}},
    )

    assert response.status_code == 200
    assert response.json() == {
        "traces": [
            {
                "id": "trace-1",
                "workspace_id": "workspace-a",
                "status": "ok",
            }
        ]
    }


def test_trace_query_requires_authorization():
    client = TestClient(create_app())

    response = client.post("/api/v2/traces/query", json={"filters": {}})

    assert response.status_code == 401


def test_trace_query_rejects_deep_filters_before_lookup(monkeypatch):
    service = TraceQueryService([{"id": "trace-1"}])

    def fail_lookup(filters):
        raise AssertionError(
            "lookup should not run for malformed trace filters"
        )

    monkeypatch.setattr(service, "_load_records", fail_lookup)
    monkeypatch.setattr(routes, "trace_service", service)

    client = TestClient(create_app())
    response = client.post(
        "/api/v2/traces/query",
        headers=AUTH_HEADERS,
        json={
            "filters": {
                "a": {
                    "b": {
                        "c": {
                            "d": {
                                "e": {
                                    "f": "too deep",
                                }
                            }
                        }
                    }
                }
            }
        },
    )

    assert response.status_code == 400
    assert "nested deeper" in response.json()["detail"]


def test_trace_query_rejects_non_object_filters(monkeypatch):
    monkeypatch.setattr(routes, "trace_service", TraceQueryService())

    client = TestClient(create_app())
    response = client.post(
        "/api/v2/traces/query",
        headers=AUTH_HEADERS,
        json={"filters": ["status", "ok"]},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "trace filters must be an object"
