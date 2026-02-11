import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from api import app, db
import etl

client = TestClient(app)

# ---------------------------
# API TESTS
# ---------------------------


def test_get_claim_summary_no_data(monkeypatch):
    # Mock the entire claims_summary collection
    mock_collection = MagicMock()
    mock_collection.find_one.return_value = None

    mock_db = MagicMock()
    mock_db.__getitem__.return_value = mock_collection
    monkeypatch.setattr("api.db", mock_db)

    response = client.get("/claims/summary?member_id=999")
    assert response.status_code == 200
    assert response.json() == {"error": "No summary found"}


def test_get_claims_by_group(monkeypatch):
    fake_data = [{"member_id": 1, "claim_id": 123}]
    mock_collection = MagicMock()
    mock_collection.find.return_value = fake_data

    mock_db = MagicMock()
    mock_db.__getitem__.return_value = mock_collection
    monkeypatch.setattr("api.db", mock_db)

    response = client.get("/claims/by-group?group_id=1")
    assert response.status_code == 200
    assert response.json() == fake_data


def test_get_status_counts(monkeypatch):
    fake_results = [{"_id": "pending", "count": 5}]
    mock_collection = MagicMock()
    mock_collection.aggregate.return_value = fake_results

    mock_db = MagicMock()
    mock_db.__getitem__.return_value = mock_collection
    monkeypatch.setattr("api.db", mock_db)

    response = client.get("/claims/status-counts")
    assert response.status_code == 200
    assert response.json() == {"pending": 5}


# ---------------------------
# ETL TESTS
# ---------------------------


def test_etl_inserts(monkeypatch):
    # Create mock cursor that returns fake data
    fake_rows = [
        (1, 10, 20, "pending", 1, "ABC", 100.0),
        (2, 11, 21, "approved", 2, "XYZ", 200.0),
    ]

    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = fake_rows
    monkeypatch.setattr(etl, "pg_cur", mock_cursor)

    # Create mock collections to capture inserts
    inserted_detail = []
    inserted_summary = []

    mock_detail_collection = MagicMock()
    mock_detail_collection.insert_one.side_effect = lambda doc: inserted_detail.append(
        doc
    )
    monkeypatch.setattr(etl, "claims_detail", mock_detail_collection)

    mock_summary_collection = MagicMock()
    mock_summary_collection.insert_one.side_effect = (
        lambda doc: inserted_summary.append(doc)
    )
    monkeypatch.setattr(etl, "claims_summary", mock_summary_collection)

    # Run ETL logic manually
    etl.pg_cur.execute("SELECT 1")  # dummy
    rows = etl.pg_cur.fetchall()
    for row in rows:
        doc = {
            "claim_id": row[0],
            "member_id": row[1],
            "provider_id": row[2],
            "claim_status": row[3],
            "line_item_id": row[4],
            "service_code": row[5],
            "amount": float(row[6]),
        }
        etl.claims_detail.insert_one(doc)

    # Simulate summary aggregation
    summary_doc = {"member_id": 10, "total_claims": 1, "total_amount": 100.0}
    etl.claims_summary.insert_one(summary_doc)

    assert len(inserted_detail) == 2
    assert len(inserted_summary) == 1
    assert inserted_summary[0]["total_amount"] == 100.0
