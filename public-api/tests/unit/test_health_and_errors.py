from fastapi.testclient import TestClient

from public_api.core.errors import ErrorCode
from public_api.main import create_app
from tests.conftest import make_settings

PROBLEM = "application/problem+json"


def assert_problem(response_json: dict[str, object], status: int, code: str) -> None:
    assert response_json["status"] == status
    assert response_json["code"] == code
    assert str(response_json["type"]).startswith("urn:cpat:public-api:problem:")
    assert response_json["title"]


def test_health_does_not_need_the_database(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_without_database_is_503_problem(client: TestClient) -> None:
    response = client.get("/ready")

    assert response.status_code == 503
    assert response.headers["content-type"] == PROBLEM
    assert response.headers["retry-after"] == "30"
    assert_problem(response.json(), 503, "service_unavailable")


def test_unknown_route_is_404_problem_without_query_string(client: TestClient) -> None:
    response = client.get("/no-existe?secreto=1")

    assert response.status_code == 404
    assert response.headers["content-type"] == PROBLEM
    body = response.json()
    assert_problem(body, 404, "not_found")
    assert body["instance"] == "/no-existe"


def test_post_is_405_problem_with_allow(client: TestClient) -> None:
    response = client.post("/health")

    assert response.status_code == 405
    assert response.headers["content-type"] == PROBLEM
    assert "GET" in response.headers["allow"]
    assert_problem(response.json(), 405, "method_not_allowed")


def test_each_error_code_has_unique_type_and_title() -> None:
    codes = list(ErrorCode)

    assert len({code.type_uri for code in codes}) == len(codes)
    assert len({code.title for code in codes}) == len(codes)


def test_docs_on_by_default(client: TestClient) -> None:
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_docs_off_returns_404() -> None:
    client = TestClient(create_app(make_settings(docs_enabled=False)))

    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 404


def test_health_and_ready_are_not_in_the_spec(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]

    assert "/health" not in paths
    assert "/ready" not in paths
