import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app, raise_server_exceptions=False)

BODY = {"original_name": "Rahul Sharma", "candidate_name": "राहुल शर्मा"}


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_screen_returns_cross_script_result():
    response = client.post("/api/v1/screen", json=BODY)
    data = response.json()

    assert response.status_code == 200
    assert data["verdict"] == "possible_match"
    assert data["detected_scripts"] == {
        "original": "Latin",
        "candidate": "Devanagari",
    }
    assert data["transliteration_evidence"]["transliteration_scheme"] == "ITRANS"


def test_screen_reverse_direction():
    response = client.post(
        "/api/v1/screen",
        json={"original_name": "राहुल शर्मा", "candidate_name": "Rahul Sharma"},
    )

    assert response.status_code == 200
    assert response.json()["similarity_score"] == 100


def test_explain_has_no_identity_decision():
    data = client.post("/api/v1/explain", json=BODY).json()

    assert data["recommendation"] == "manual_review"
    assert "risk_level" not in data
    assert data["transliteration_matches"]


def test_analyze_combines_screening_and_explanation():
    data = client.post("/api/v1/analyze", json=BODY).json()
    screen = client.post("/api/v1/screen", json=BODY).json()
    explain = client.post("/api/v1/explain", json=BODY).json()

    assert data["screening"] == screen
    assert data["explanation"] == explain


@pytest.mark.parametrize(
    "path", ["/api/v1/screen", "/api/v1/explain", "/api/v1/analyze"]
)
@pytest.mark.parametrize(
    "body",
    [
        {},
        {"original_name": "Rahul"},
        {"original_name": "", "candidate_name": "Rahul"},
        {"original_name": "   ", "candidate_name": "Rahul"},
        {"original_name": "Rahul", "candidate_name": "x" * 201},
        {"original_name": 5, "candidate_name": "Rahul"},
    ],
)
def test_invalid_requests_return_consistent_422(path, body):
    response = client.post(path, json=body)
    data = response.json()

    assert response.status_code == 422
    assert isinstance(data["detail"], str)
    assert data["error_code"] == "validation_error"
    assert data["errors"]


@pytest.mark.parametrize(
    "path", ["/api/v1/screen", "/api/v1/explain", "/api/v1/analyze"]
)
def test_punctuation_only_names_return_invalid_input(path):
    response = client.post(
        path, json={"original_name": "!!!", "candidate_name": "Rahul"}
    )

    assert response.status_code == 422
    assert response.json()["error_code"] == "invalid_input"


def test_malformed_json_is_422():
    response = client.post(
        "/api/v1/screen",
        content="{not json",
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422


def test_unknown_route_uses_consistent_error_format():
    response = client.get("/api/v1/nope")

    assert response.status_code == 404
    assert response.json()["error_code"] == "not_found"


def test_unexpected_error_returns_generic_500(monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("secret internals")

    monkeypatch.setattr("app.main.match_names", boom)
    response = client.post("/api/v1/screen", json=BODY)

    assert response.status_code == 500
    assert response.json()["error_code"] == "internal_error"
    assert "secret" not in response.text


def test_evaluation_endpoint_flags_synthetic_labels():
    data = client.get("/api/v1/evaluation").json()

    assert data["benchmark"]["overall"]["total"] == 150
    assert data["benchmark"]["label_type"] == "synthetic_assumed_labels"
    assert "results" not in data["benchmark"]
    assert "not verified identity ground truth" in data["benchmark"]["label_notice"]


def test_evaluation_endpoint_can_include_results():
    data = client.get("/api/v1/evaluation?include_results=true").json()

    assert len(data["benchmark"]["results"]) == 150


def test_evaluation_markdown_report():
    response = client.get("/api/v1/evaluation/report")

    assert response.status_code == 200
    assert "NAAM Evaluation Report" in response.text


def test_cors_allows_local_frontend():
    response = client.options(
        "/api/v1/analyze",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
