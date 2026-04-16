from __future__ import annotations

from app.database import get_connection


SEED_SCENARIOS = [
    {
        "name": "student",
        "monthly_income": 18000,
        "monthly_expenses": 16000,
        "total_debt": 45000,
        "total_savings": 8000,
        "emergency_fund_months": 0.5,
    },
    {
        "name": "salaried",
        "monthly_income": 85000,
        "monthly_expenses": 52000,
        "total_debt": 180000,
        "total_savings": 210000,
        "emergency_fund_months": 4.0,
    },
    {
        "name": "debt_heavy",
        "monthly_income": 60000,
        "monthly_expenses": 58000,
        "total_debt": 900000,
        "total_savings": 12000,
        "emergency_fund_months": 0.4,
    },
    {
        "name": "high_savings",
        "monthly_income": 110000,
        "monthly_expenses": 60000,
        "total_debt": 50000,
        "total_savings": 900000,
        "emergency_fund_months": 8.0,
    },
]


def load_seed_scenario(name: str) -> bool:
    scenario = next((s for s in SEED_SCENARIOS if s["name"] == name), None)
    if not scenario:
        return False

    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO financial_profiles (
                user_id, monthly_income, monthly_expenses, total_debt, total_savings,
                emergency_fund_months, goals_json, updated_at
            ) VALUES (1, ?, ?, ?, ?, ?, '[]', CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                monthly_income = excluded.monthly_income,
                monthly_expenses = excluded.monthly_expenses,
                total_debt = excluded.total_debt,
                total_savings = excluded.total_savings,
                emergency_fund_months = excluded.emergency_fund_months,
                goals_json = excluded.goals_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                scenario["monthly_income"],
                scenario["monthly_expenses"],
                scenario["total_debt"],
                scenario["total_savings"],
                scenario["emergency_fund_months"],
            ),
        )
        conn.commit()
    finally:
        conn.close()

    return True
