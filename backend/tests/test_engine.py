"""Comprehensive backend tests for FRAUDGUARD AI engine and REST API."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

from fastapi.testclient import TestClient
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.main import create_app
from app.storage import SQLiteRepository


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    db_file = tmp_path / "test_fraudguard.db"
    repo = SQLiteRepository(str(db_file))
    app = create_app(repo=repo)
    return TestClient(app)


def test_health_and_empty_dashboard(client: TestClient) -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"
    assert health.json()["storage_backend"] == "sqlite"

    dash = client.get("/api/dashboard")
    assert dash.status_code == 200
    data = dash.json()
    assert data["total_transactions"] == 0
    assert data["approved_count"] == 0
    assert data["challenged_count"] == 0
    assert data["blocked_count"] == 0
    assert data["active_alerts_count"] == 0


def test_scenario_1_normal_transaction_approved(client: TestClient) -> None:
    resp = client.post(
        "/api/transactions/analyze",
        json={
            "user_id": "USR-1001",
            "payment_method": "UPI",
            "amount": 1250.0,
            "location": "Bengaluru, IN",
            "merchant_id": "MERCH-GROCERY-01",
            "device_id": "DEV-PIXEL-1001",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["transaction_id"].startswith("TXN-")
    assert body["decision"] == "APPROVE"
    assert body["risk_score"] <= 29
    assert body["risk_level"] == "LOW"
    assert body["verification"] is None


def test_scenario_2_suspicious_high_value_challenged(client: TestClient) -> None:
    resp = client.post(
        "/api/transactions/analyze",
        json={
            "user_id": "USR-1002",
            "payment_method": "Card",
            "amount": 185000.0,
            "location": "Mumbai, IN",
            "merchant_id": "MERCH-LUXURY-88",
            "device_id": "DEV-IPHONE-2002",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["decision"] == "CHALLENGE"
    assert 30 <= body["risk_score"] <= 69
    assert body["verification"] is not None
    assert body["verification"]["required"] is True
    assert "3-D Secure" in body["verification"]["challenge_type"]


def test_scenario_3_rapid_transactions_from_one_user(client: TestClient) -> None:
    base = datetime(2026, 6, 1, 10, 0, 0, tzinfo=timezone.utc)
    txs = [
        {
            "user_id": "USR-1003",
            "payment_method": "UPI",
            "amount": 1800.0,
            "location": "New Delhi, IN",
            "merchant_id": "MERCH-FOOD-12",
            "device_id": "DEV-ONEPLUS-3003",
            "timestamp": base.isoformat(),
        },
        {
            "user_id": "USR-1003",
            "payment_method": "UPI",
            "amount": 4500.0,
            "location": "New Delhi, IN",
            "merchant_id": "MERCH-RETAIL-44",
            "device_id": "DEV-ONEPLUS-3003",
            "timestamp": (base + timedelta(minutes=1)).isoformat(),
        },
        {
            "user_id": "USR-1003",
            "payment_method": "UPI",
            "amount": 29000.0,
            "location": "New Delhi, IN",
            "merchant_id": "MERCH-ELEC-77",
            "device_id": "DEV-ONEPLUS-3003",
            "timestamp": (base + timedelta(minutes=2)).isoformat(),
        },
    ]
    results = [client.post("/api/transactions/analyze", json=t).json() for t in txs]
    assert results[0]["decision"] == "APPROVE"
    assert results[2]["decision"] == "BLOCK"
    assert "Rapid Transaction Burst" in results[2]["detected_patterns"]
    assert "Unusual Spending Spike" in results[2]["detected_patterns"]


def test_scenario_4_unusual_locations_geo_velocity(client: TestClient) -> None:
    base = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
    first = client.post(
        "/api/transactions/analyze",
        json={
            "user_id": "USR-1004",
            "payment_method": "Card",
            "amount": 3200.0,
            "location": "Bengaluru, IN",
            "merchant_id": "MERCH-CAFE-05",
            "device_id": "DEV-MACBOOK-4004",
            "timestamp": base.isoformat(),
        },
    ).json()
    assert first["decision"] == "APPROVE"

    second = client.post(
        "/api/transactions/analyze",
        json={
            "user_id": "USR-1004",
            "payment_method": "Card",
            "amount": 62000.0,
            "location": "London, UK",
            "merchant_id": "MERCH-TECH-19",
            "device_id": "DEV-UNKNOWN-991",
            "timestamp": (base + timedelta(minutes=10)).isoformat(),
        },
    ).json()
    assert second["decision"] == "BLOCK"
    assert second["risk_score"] >= 70
    assert "Multiple Locations in Short Period" in second["detected_patterns"]
    assert "Unrecognized Device for User" in second["detected_patterns"]


def test_scenario_5_repeated_suspicious_attempts(client: TestClient) -> None:
    base = datetime(2026, 6, 1, 14, 0, 0, tzinfo=timezone.utc)
    payload = {
        "user_id": "USR-1005",
        "payment_method": "UPI",
        "amount": 32000.0,
        "location": "Hyderabad, IN",
        "merchant_id": "MERCH-CRYPTO-09",
        "device_id": "DEV-REDMI-5005",
    }
    r1 = client.post(
        "/api/transactions/analyze",
        json={**payload, "timestamp": base.isoformat()},
    ).json()
    r2 = client.post(
        "/api/transactions/analyze",
        json={**payload, "timestamp": (base + timedelta(minutes=1)).isoformat()},
    ).json()

    assert r1["decision"] == "CHALLENGE"
    assert r2["decision"] == "BLOCK"
    assert "Repeated Transaction Attempt" in r2["detected_patterns"]
    assert "High-Risk Merchant Indicator" in r2["detected_patterns"]


def test_shared_device_detection_across_users(client: TestClient) -> None:
    base = datetime(2026, 6, 1, 16, 0, 0, tzinfo=timezone.utc)
    client.post(
        "/api/transactions/analyze",
        json={
            "user_id": "USR-A",
            "payment_method": "UPI",
            "amount": 500.0,
            "location": "Pune, IN",
            "merchant_id": "MERCH-SHOP-01",
            "device_id": "DEV-SHARED-777",
            "timestamp": base.isoformat(),
        },
    )
    second = client.post(
        "/api/transactions/analyze",
        json={
            "user_id": "USR-B",
            "payment_method": "UPI",
            "amount": 500.0,
            "location": "Pune, IN",
            "merchant_id": "MERCH-SHOP-02",
            "device_id": "DEV-SHARED-777",
            "timestamp": (base + timedelta(minutes=5)).isoformat(),
        },
    ).json()
    assert second["decision"] == "CHALLENGE"
    assert "Device Shared Across Multiple Accounts" in second["detected_patterns"]


def test_configurable_thresholds_and_validation(client: TestClient) -> None:
    cfg = client.get("/api/config").json()
    assert cfg["approve_max"] == 29
    assert cfg["challenge_max"] == 69

    # Reject invalid thresholds where approve_max >= challenge_max
    bad = client.put("/api/config", json={**cfg, "approve_max": 75, "challenge_max": 60})
    assert bad.status_code == 400

    # Tighten threshold so moderate amount triggers CHALLENGE
    tight = client.put("/api/config", json={**cfg, "upi_high_amount": 5000.0})
    assert tight.status_code == 200

    res = client.post(
        "/api/transactions/analyze",
        json={
            "user_id": "USR-CFG",
            "payment_method": "UPI",
            "amount": 6000.0,
            "location": "Chennai, IN",
            "merchant_id": "MERCH-BOOKS-01",
            "device_id": "DEV-CFG-01",
        },
    ).json()
    assert "Elevated Transaction Amount" in res["detected_patterns"]

    # Reset config
    reset = client.post("/api/config/reset")
    assert reset.status_code == 200
    assert reset.json()["upi_high_amount"] == 25000.0


def test_input_validation_rejects_missing_or_invalid_fields(client: TestClient) -> None:
    resp = client.post(
        "/api/transactions/analyze",
        json={
            "user_id": "U",
            "payment_method": "UPI",
            "amount": -100,
            "location": "Bengaluru",
            "merchant_id": "M1",
            "device_id": "D1",
        },
    )
    assert resp.status_code == 422


def test_demo_runner_dashboard_alerts_and_report_export(client: TestClient) -> None:
    demo = client.post("/api/scenarios/run-demo")
    assert demo.status_code == 200
    results = demo.json()
    assert len(results) == 10

    decisions = {r["decision"] for r in results}
    assert decisions == {"APPROVE", "CHALLENGE", "BLOCK"}

    dash = client.get("/api/dashboard").json()
    assert dash["total_transactions"] == 10
    assert dash["approved_count"] + dash["challenged_count"] + dash["blocked_count"] == 10
    assert dash["active_alerts_count"] > 0

    alerts = client.get("/api/alerts").json()
    assert len(alerts) > 0
    first_alert_id = alerts[0]["alert_id"]
    patched = client.patch(f"/api/alerts/{first_alert_id}", json={"status": "REVIEWED"})
    assert patched.status_code == 200
    assert patched.json()["status"] == "REVIEWED"

    # Export CSV & JSON reports
    csv_export = client.post("/api/reports/export?format=csv")
    assert csv_export.status_code == 200
    csv_meta = csv_export.json()
    assert csv_meta["record_count"] == 10
    dl = client.get(csv_meta["download_url"])
    assert dl.status_code == 200
    assert "Transaction ID" in dl.text

    json_export = client.post("/api/reports/export?format=json")
    assert json_export.status_code == 200
    assert json_export.json()["format"] == "json"
