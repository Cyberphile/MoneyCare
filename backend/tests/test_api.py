from __future__ import annotations

import io
import os
from pathlib import Path

from fastapi.testclient import TestClient

# Ensure tests use local sqlite file under backend/
os.environ["DATABASE_PATH"] = str(Path(__file__).resolve().parent / "test_moneycare.db")
os.environ["OPENAI_API_KEY"] = ""

from app.database import init_db  # noqa: E402
from app.main import app  # noqa: E402


client = TestClient(app)


AUTH_HEADERS: dict[str, str] = {}


def setup_module() -> None:
    init_db()
    token = client.post("/api/auth/demo").json()["access_token"]
    AUTH_HEADERS["Authorization"] = f"Bearer {token}"


def test_profile_validation_rejects_negative() -> None:
    payload = {
        "monthly_income": 50000,
        "monthly_expenses": -10,
        "total_debt": 10000,
        "total_savings": 5000,
        "goals": [],
    }
    res = client.post("/api/profile", json=payload, headers=AUTH_HEADERS)
    assert res.status_code == 422


def test_profile_upload_and_checkup_flow() -> None:
    profile = {
        "monthly_income": 80000,
        "monthly_expenses": 52000,
        "total_debt": 150000,
        "total_savings": 95000,
        "emergency_fund_months": 2,
        "age": 27,
        "tax_saving_preference": True,
        "goals": [{"title": "Emergency fund", "target_amount": 180000}],
    }
    res_profile = client.post("/api/profile", json=profile, headers=AUTH_HEADERS)
    assert res_profile.status_code == 200

    csv_content = "date,description,amount,category\n2026-03-01,Salary,80000,salary\n2026-03-02,Rent,-18000,rent\n2026-03-03,Food,-3500,groceries\n"
    files = {"file": ("tx.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    res_upload = client.post("/api/transactions/upload", files=files, headers=AUTH_HEADERS)
    assert res_upload.status_code == 200
    assert (res_upload.json()["inserted"] + res_upload.json()["duplicates_skipped"]) >= 1

    res_train = client.post("/api/ml/train?demo_mode=true", headers=AUTH_HEADERS)
    assert res_train.status_code == 200
    assert res_train.json()["samples"] >= 1000

    res_checkup = client.post("/api/checkup/run", headers=AUTH_HEADERS)
    assert res_checkup.status_code == 200
    body = res_checkup.json()
    assert "report" in body
    assert 0 <= body["report"]["score"] <= 100
    assert body["ml_insights"] is not None
    assert "rule_based_score" in body
    assert "score_breakdown" in body
    assert "goal_based_recommendations" in body
    assert len(body["goal_based_recommendations"]) >= 1
    assert body["goal_based_recommendations"][0]["goal_title"] == "Emergency fund"

    res_latest = client.get("/api/checkup/latest", headers=AUTH_HEADERS)
    assert res_latest.status_code == 200
    assert res_latest.json()["latest"] is not None
    assert res_latest.json()["latest"]["rule_based_score"] is not None
    assert res_latest.json()["latest"]["score_breakdown"] is not None
    assert res_latest.json()["latest"]["explainability"] is not None

    res_history = client.get("/api/checkup/history", headers=AUTH_HEADERS)
    assert res_history.status_code == 200
    assert len(res_history.json()["reports"]) >= 1
    assert res_history.json()["reports"][0]["rule_based_score"] is not None


def test_upload_rejects_non_csv() -> None:
    files = {"file": ("bad.txt", io.BytesIO(b"hello"), "text/plain")}
    res = client.post("/api/transactions/upload", files=files, headers=AUTH_HEADERS)
    assert res.status_code == 400


def test_ml_and_dashboard_endpoints() -> None:
    profile = {
        "monthly_income": 70000,
        "monthly_expenses": 50000,
        "total_debt": 120000,
        "total_savings": 50000,
        "emergency_fund_months": 1.5,
        "goals": [],
    }
    client.post("/api/profile", json=profile, headers=AUTH_HEADERS)
    client.post("/api/ml/train?demo_mode=true", headers=AUTH_HEADERS)

    res_pred = client.post("/api/ml/predict", headers=AUTH_HEADERS)
    assert res_pred.status_code == 200
    pred = res_pred.json()
    assert 0 <= pred["score"] <= 100
    assert pred["risk_level"] in {"low", "medium", "high"}

    res_analytics = client.get("/api/dashboard/analytics", headers=AUTH_HEADERS)
    assert res_analytics.status_code == 200
    payload = res_analytics.json()
    assert "spending_distribution" in payload
    assert "score_trend" in payload


def test_chat_endpoints() -> None:
    res_ask = client.post(
        "/api/chat/ask",
        json={"message": "How can I improve my financial score?"},
        headers=AUTH_HEADERS,
    )
    assert res_ask.status_code == 200
    assert "reply" in res_ask.json()
    assert res_ask.json()["mode"] in {"llm", "fallback"}
    assert "llm_available" in res_ask.json()
    assert "llm_configured" in res_ask.json()

    res_hist = client.get("/api/chat/history", headers=AUTH_HEADERS)
    assert res_hist.status_code == 200
    assert len(res_hist.json()["messages"]) >= 1

    res_status = client.get("/api/chat/status", headers=AUTH_HEADERS)
    assert res_status.status_code == 200
    assert res_status.json()["mode"] in {"llm", "fallback"}
    assert "response_mode" in res_status.json()


def test_chat_credit_card_reply_is_question_aware() -> None:
    profile = {
        "monthly_income": 40000,
        "monthly_expenses": 30000,
        "total_debt": 40000,
        "total_savings": 50000,
        "emergency_fund_months": 1.5,
        "goals": [],
    }
    client.post("/api/profile", json=profile, headers=AUTH_HEADERS)
    res = client.post(
        "/api/chat/ask",
        json={"message": "Should I buy a new credit card?"},
        headers=AUTH_HEADERS,
    )
    assert res.status_code == 200
    reply = res.json()["reply"].lower()
    assert "credit card" in reply
    assert "not a good idea" in reply or "avoid" in reply or "reasonable" in reply


def test_chat_timeline_reply_is_not_generic_score_repeat() -> None:
    profile = {
        "monthly_income": 90000,
        "monthly_expenses": 55000,
        "total_debt": 180000,
        "total_savings": 70000,
        "emergency_fund_months": 2,
        "goals": [{"title": "Emergency fund", "target_amount": 180000}],
    }
    client.post("/api/profile", json=profile, headers=AUTH_HEADERS)
    csv_content = (
        "date,description,amount,category\n"
        "2026-01-01,Salary,90000,salary\n"
        "2026-01-02,Rent,-22000,rent\n"
        "2026-01-03,Groceries,-6000,groceries\n"
        "2026-02-01,Salary,90000,salary\n"
        "2026-02-02,Rent,-22000,rent\n"
        "2026-02-03,Groceries,-5500,groceries\n"
    )
    files = {"file": ("timeline.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    client.post("/api/transactions/upload", files=files, headers=AUTH_HEADERS)
    client.post("/api/checkup/run", headers=AUTH_HEADERS)
    res = client.post(
        "/api/chat/ask",
        json={"message": "According to you, in how much month will I increase my score?"},
        headers=AUTH_HEADERS,
    )
    assert res.status_code == 200
    reply = res.json()["reply"].lower()
    assert "month" in reply
    assert "score is" not in reply[:60]


def test_chat_emergency_fund_question_has_specific_fallback_answer() -> None:
    profile = {
        "monthly_income": 60000,
        "monthly_expenses": 35000,
        "total_debt": 50000,
        "total_savings": 40000,
        "emergency_fund_months": 1.5,
        "age": 28,
        "tax_saving_preference": False,
        "goals": [],
    }
    client.post("/api/profile", json=profile, headers=AUTH_HEADERS)
    res = client.post(
        "/api/chat/ask",
        json={"message": "How many months of funds do I need to save?"},
        headers=AUTH_HEADERS,
    )
    assert res.status_code == 200
    reply = res.json()["reply"].lower()
    assert "months of essential expenses" in reply or "emergency fund target" in reply or "aim for about" in reply


def test_tax_saving_preference_influences_goal_scheme_recommendation() -> None:
    profile = {
        "monthly_income": 100000,
        "monthly_expenses": 45000,
        "total_debt": 60000,
        "total_savings": 200000,
        "emergency_fund_months": 6,
        "age": 31,
        "tax_saving_preference": True,
        "goals": [{"title": "Tax saving wealth goal", "target_amount": 2500000}],
    }
    res_profile = client.post("/api/profile", json=profile, headers=AUTH_HEADERS)
    assert res_profile.status_code == 200

    res_checkup = client.post("/api/checkup/run", headers=AUTH_HEADERS)
    assert res_checkup.status_code == 200
    goal_recs = res_checkup.json()["goal_based_recommendations"]
    assert len(goal_recs) >= 1
    assert goal_recs[0]["recommended_option"] in {
        "Public Provident Fund (PPF)",
        "National Pension System (NPS)",
        "ELSS Mutual Fund SIP",
    }
