from datetime import date
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app import validators as validators_module
from app.config import settings
from app.main import app

client = TestClient(app)


class _FixedDate(date):
    """Deterministic replacement for date.today() inside tests."""

    @classmethod
    def today(cls) -> date:
        return cls(2026, 6, 1)


def _valid_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "policy_number": "POL-2026-0001",
        "insurer_name": "Demo Shield Insurance",
        "holder_name": "Aarav Test",
        "policy_type": "HEALTH",
        "start_date": "2026-01-01",
        "end_date": "2026-12-31",
        "sum_insured": 500000.00,
        "premium_amount": 12500.50,
        "currency": "INR",
        "nominees": [
            {"name": "Maya Test", "relationship": "SPOUSE", "share_percent": 100.0}
        ],
    }
    payload.update(overrides)
    return payload


def _assert_validation_error(response) -> dict:
    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "validation_error"
    assert UUID(body["request_id"])
    assert response.headers["x-request-id"] == body["request_id"]
    assert body["details"]
    for detail in body["details"]:
        assert not detail["message"].startswith("Value error, ")
        assert "input" not in detail
    return body


def test_health_returns_ok_and_request_id() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": settings.app_version}
    assert UUID(response.headers["x-request-id"])


def test_valid_policy_normalizes_fields() -> None:
    payload = _valid_payload(
        policy_number=" pol-2026-0001 ",
        holder_name="  Aarav   Test  ",
        currency="inr",
        nominees=[
            {"name": "  Maya   Test  ", "relationship": " spouse ", "share_percent": 100}
        ],
    )
    response = client.post("/api/v1/policies/validate", json=payload)
    assert response.status_code == 200
    assert UUID(response.headers["x-request-id"])
    body = response.json()
    assert body["valid"] is True
    normalized = body["normalized_policy"]
    assert normalized["policy_number"] == "POL-2026-0001"
    assert normalized["holder_name"] == "Aarav Test"
    assert normalized["currency"] == "INR"
    assert normalized["nominees"][0]["name"] == "Maya Test"
    assert normalized["nominees"][0]["relationship"] == "SPOUSE"


def test_policy_expiring_in_30_days_warns(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(validators_module, "date", _FixedDate)
    payload = _valid_payload(start_date="2026-01-01", end_date="2026-07-01")

    response = client.post("/api/v1/policies/validate", json=payload)
    assert response.status_code == 200
    assert response.json()["warnings"] == [
        "Policy expires in 30 days (within 30 days)."
    ]


def test_policy_expiring_in_31_days_has_no_warning(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(validators_module, "date", _FixedDate)
    payload = _valid_payload(start_date="2026-01-01", end_date="2026-07-02")

    response = client.post("/api/v1/policies/validate", json=payload)
    assert response.status_code == 200
    assert response.json()["warnings"] == []


def test_expired_policy_returns_warning(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(validators_module, "date", _FixedDate)
    payload = _valid_payload(start_date="2025-05-01", end_date="2026-05-31")

    response = client.post("/api/v1/policies/validate", json=payload)
    assert response.status_code == 200
    assert response.json()["warnings"] == ["Policy has already expired."]


def test_flipped_dates_rejected() -> None:
    payload = _valid_payload(start_date="2026-06-01", end_date="2026-01-01")
    body = _assert_validation_error(
        client.post("/api/v1/policies/validate", json=payload)
    )
    assert "end_date" in body["details"][0]["message"]


def test_equal_dates_rejected() -> None:
    payload = _valid_payload(start_date="2026-06-01", end_date="2026-06-01")
    body = _assert_validation_error(
        client.post("/api/v1/policies/validate", json=payload)
    )
    assert "end_date" in body["details"][0]["message"]


def test_premium_equal_to_sum_insured_rejected() -> None:
    payload = _valid_payload(sum_insured=500000, premium_amount=500000)
    body = _assert_validation_error(
        client.post("/api/v1/policies/validate", json=payload)
    )
    assert "premium_amount" in body["details"][0]["message"]


def test_negative_sum_insured_rejected() -> None:
    payload = _valid_payload(sum_insured=-50000)
    body = _assert_validation_error(
        client.post("/api/v1/policies/validate", json=payload)
    )
    assert body["details"][0]["field"] == "sum_insured"


def test_nominees_sum_90_rejected() -> None:
    payload = _valid_payload(
        nominees=[
            {"name": "Maya Test", "relationship": "SPOUSE", "share_percent": 90}
        ]
    )
    body = _assert_validation_error(
        client.post("/api/v1/policies/validate", json=payload)
    )
    assert "90" in body["details"][0]["message"]


def test_empty_nominees_rejected() -> None:
    payload = _valid_payload(nominees=[])
    body = _assert_validation_error(
        client.post("/api/v1/policies/validate", json=payload)
    )
    assert body["details"][0]["field"] == "nominees"


def test_float_trap_nominee_shares_accepted() -> None:
    payload = _valid_payload(
        nominees=[
            {"name": "Maya Test", "relationship": "SPOUSE", "share_percent": 10.1},
            {"name": "Rohan Test", "relationship": "SIBLING", "share_percent": 20.2},
            {"name": "Diya Test", "relationship": "PARENT", "share_percent": 69.7},
        ]
    )
    response = client.post("/api/v1/policies/validate", json=payload)
    assert response.status_code == 200
    assert response.json()["valid"] is True


def test_non_string_policy_number_returns_422() -> None:
    payload = _valid_payload(policy_number=12345)
    body = _assert_validation_error(
        client.post("/api/v1/policies/validate", json=payload)
    )
    assert body["details"][0]["field"] == "policy_number"


def test_null_holder_name_returns_422() -> None:
    payload = _valid_payload(holder_name=None)
    body = _assert_validation_error(
        client.post("/api/v1/policies/validate", json=payload)
    )
    assert body["details"][0]["field"] == "holder_name"


@pytest.mark.parametrize("bad_currency", ["US1", "IN", "INDIA"])
def test_invalid_currency_rejected(bad_currency: str) -> None:
    payload = _valid_payload(currency=bad_currency)
    body = _assert_validation_error(
        client.post("/api/v1/policies/validate", json=payload)
    )
    assert body["details"][0]["field"] == "currency"


def test_extra_unknown_field_rejected() -> None:
    payload = _valid_payload(secret_hack=True)
    body = _assert_validation_error(
        client.post("/api/v1/policies/validate", json=payload)
    )
    assert body["details"][0]["field"] == "secret_hack"


def test_unhandled_exception_hides_internal_details(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def boom(_policy) -> list[str]:
        raise RuntimeError("secret db password")

    monkeypatch.setattr(main_module, "get_policy_warnings", boom)
    safe_client = TestClient(app, raise_server_exceptions=False)

    response = safe_client.post("/api/v1/policies/validate", json=_valid_payload())
    assert response.status_code == 500
    assert "secret db password" not in response.text
    body = response.json()
    assert body["error"] == "internal_server_error"
    assert body["message"] == "An unexpected error occurred."
    assert UUID(body["request_id"])
    assert response.headers["x-request-id"] == body["request_id"]


def test_request_logs_exclude_pii(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level("INFO", logger="insure_digitizer.requests"):
        response = client.post("/api/v1/policies/validate", json=_valid_payload())

    assert response.status_code == 200
    request_id = response.headers["x-request-id"]
    log_text = caplog.text
    assert request_id in log_text
    assert "method=POST" in log_text
    assert "path=/api/v1/policies/validate" in log_text
    assert "status_code=200" in log_text
    assert "latency_ms=" in log_text
    assert "Aarav Test" not in log_text
    assert "Maya Test" not in log_text
    assert "POL-2026-0001" not in log_text
