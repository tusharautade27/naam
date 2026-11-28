"""API integration tests for six-script investigation, watchlist, bulk CSV, and audits."""

from fastapi.testclient import TestClient

from app.security.csv_handler import DEFAULT_MAX_CSV_BYTES

from app.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_investigate_endpoint_six_script_and_metadata():
    resp = client.post(
        "/api/v1/investigate",
        json={
            "original_name": "Zhang Wei",
            "candidate_name": "张伟",
            "original_location": "China",
            "candidate_location": "China",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["human_approval_required"] is True
    assert data["screening"]["detected_scripts"]["candidate"] == "Han"
    assert data["linguist"]["candidate"]["naming_convention"] == "east_asian_family_first"
    assert data["metadata_checks"]["location"]["status"] == "match"


def test_linguist_parse_endpoint():
    resp = client.post("/api/v1/linguist/parse", json={"name": "Sharma, Rahul"})
    assert resp.status_code == 200
    assert resp.json()["naming_convention"] == "family_first_comma_delimited"


def test_watchlist_sample_and_top10_screening():
    sample = client.get("/api/v1/watchlist/sample")
    assert sample.status_code == 200
    assert sample.json()["metadata"]["source_type"] == "documented_local_sample_data"

    screen = client.post(
        "/api/v1/screen/watchlist",
        json={"query_name": "Rahul Sharma", "dob": "1985-09-14", "top_k": 10},
    )
    assert screen.status_code == 200
    data = screen.json()
    assert len(data["candidates"]) == 10
    assert data["candidates"][0]["record_id"] == "UN-SAMPLE-005"
    assert data["candidates"][0]["human_approval_required"] is True


def test_bulk_csv_upload_validation_and_formula_safe_export():
    csv_bytes = (
        "original_name,candidate_name,dob,location\n"
        "Rahul Sharma,राहुल शर्मा,1985-09-14,India\n"
        "=cmd|'/C calc'!A0,Rahul Sharma,,\n"
        "!!!,Rahul,,\n"
    ).encode("utf-8")

    resp = client.post(
        "/api/v1/screen/bulk",
        files={"file": ("test.csv", csv_bytes, "text/csv")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["mode"] == "pair_screening"
    assert data["total_valid_rows"] == 2
    assert len(data["validation_errors"]) == 1

    # Formula injection neutralization on export
    export_resp = client.post("/api/v1/screen/bulk/export", json={"rows": data["results"]})
    assert export_resp.status_code == 200
    assert "'=cmd|" in export_resp.text


def test_bulk_csv_rejects_non_csv_extension():
    resp = client.post(
        "/api/v1/screen/bulk",
        files={"file": ("bad.txt", b"original_name\nRahul", "text/plain")},
    )
    assert resp.status_code == 422



def test_bulk_csv_rejects_oversized_upload():
    oversized_csv = b"a" * (DEFAULT_MAX_CSV_BYTES + 1)

    resp = client.post(
        "/api/v1/screen/bulk",
        files={"file": ("large.csv", oversized_csv, "text/csv")},
    )

    assert resp.status_code == 413


def test_review_status_and_adversary_and_comprehensive_endpoints():
    rev = client.post(
        "/api/v1/review/status",
        json={"case_key": "test::case1", "status": "escalated", "reviewer_note": "Check DOB"},
    )
    assert rev.status_code == 200
    assert rev.json()["status"] == "escalated"

    adv = client.post("/api/v1/adversary/run", json={"name": "Rahul Sharma"})
    assert adv.status_code == 200
    assert adv.json()["total_attacks"] == 12

    comp = client.get("/api/v1/evaluation/comprehensive")
    assert comp.status_code == 200
    body = comp.json()
    assert "baselines_test" in body
    assert "retriever_trained_test" in body
    assert "adversary_red_team" in body
    assert "risk_control" in body
    assert "fairness_audit" in body
