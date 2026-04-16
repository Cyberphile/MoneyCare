from __future__ import annotations

from collections import defaultdict
from statistics import pstdev


WEIGHTS = {
    "savings_rate": 22,
    "debt_to_income": 20,
    "fixed_obligation_ratio": 18,
    "expense_stability": 12,
    "emergency_fund": 10,
    "discretionary_ratio": 8,
    "income_stability": 5,
    "net_cashflow_trend": 5,
}


def _clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def _daily_expenses(transactions: list[dict]) -> list[float]:
    by_day: dict[str, float] = defaultdict(float)
    for tx in transactions:
        amt = float(tx["amount"])
        if amt < 0:
            by_day[tx["tx_date"]] += abs(amt)
    return list(by_day.values())


def _fallback_advanced_features(summary: dict, transactions: list[dict]) -> dict:
    income = float(summary.get("income", 0))

    fixed_cats = {"housing", "utilities", "debt_payment", "insurance", "bills"}
    discretionary_cats = {"lifestyle", "entertainment", "travel", "shopping", "food"}

    total_spend = sum(abs(float(tx["amount"])) for tx in transactions if float(tx["amount"]) < 0)
    fixed_spend = sum(
        abs(float(tx["amount"]))
        for tx in transactions
        if float(tx["amount"]) < 0 and tx.get("category") in fixed_cats
    )
    discretionary_spend = sum(
        abs(float(tx["amount"]))
        for tx in transactions
        if float(tx["amount"]) < 0 and tx.get("category") in discretionary_cats
    )

    return {
        "fixed_obligation_ratio": fixed_spend / max(income, 1.0),
        "discretionary_ratio": discretionary_spend / max(total_spend, 1.0),
        "income_stability": 0.15,
        "net_cashflow_trend": 0.0,
    }


def calculate_rule_based_score(summary: dict, transactions: list[dict]) -> dict:
    income = float(summary.get("income", 0))
    expenses = float(summary.get("expenses", 0))
    debt = float(summary.get("debt", 0))
    emergency = float(summary.get("emergency_fund_months", 0))

    savings_rate = ((income - expenses) / income) if income > 0 else 0.0
    debt_to_income = debt / max(income * 12, 1.0)

    daily = _daily_expenses(transactions)
    if len(daily) >= 2:
        mean = sum(daily) / len(daily)
        volatility = pstdev(daily) / max(mean, 1)
    else:
        volatility = 0.2

    adv = summary.get("advanced_features") or _fallback_advanced_features(summary, transactions)
    fixed_obligation_ratio = float(adv.get("fixed_obligation_ratio", 0.0))
    discretionary_ratio = float(adv.get("discretionary_ratio", 0.0))
    income_stability = float(adv.get("income_stability", 0.15))
    net_cashflow_trend = float(adv.get("net_cashflow_trend", 0.0))

    factor_scores = {
        "savings_rate": _clamp(savings_rate / 0.35),
        "debt_to_income": _clamp(1 - (debt_to_income / 0.8)),
        "fixed_obligation_ratio": _clamp(1 - (fixed_obligation_ratio / 0.65)),
        "expense_stability": _clamp(1 - (volatility / 0.8)),
        "emergency_fund": _clamp(emergency / 6),
        "discretionary_ratio": _clamp(1 - (discretionary_ratio / 0.45)),
        "income_stability": _clamp(1 - (income_stability / 0.35)),
        "net_cashflow_trend": _clamp((net_cashflow_trend + 1) / 2),
    }

    weighted_points = {k: round(v * WEIGHTS[k], 2) for k, v in factor_scores.items()}
    total = int(round(sum(weighted_points.values())))

    return {
        "rule_based_score": max(0, min(100, total)),
        "weights": WEIGHTS,
        "factor_scores": factor_scores,
        "weighted_points": weighted_points,
        "derived_metrics": {
            "savings_rate": round(savings_rate, 4),
            "debt_to_income": round(debt_to_income, 4),
            "fixed_obligation_ratio": round(fixed_obligation_ratio, 4),
            "expense_volatility": round(volatility, 4),
            "discretionary_ratio": round(discretionary_ratio, 4),
            "income_stability": round(income_stability, 4),
            "net_cashflow_trend": round(net_cashflow_trend, 4),
        },
    }


def explain_score(score_bundle: dict) -> dict:
    weighted = score_bundle["weighted_points"]
    ordered = sorted(weighted.items(), key=lambda x: x[1])

    weakest = ordered[:3]
    strongest = ordered[-3:]

    reasons_low = [f"{name.replace('_', ' ')} is reducing the score" for name, _ in weakest]
    reasons_high = [f"{name.replace('_', ' ')} is supporting the score" for name, _ in strongest]

    return {
        "weakest_factors": [{"factor": k, "points": v} for k, v in weakest],
        "strongest_factors": [{"factor": k, "points": v} for k, v in strongest],
        "summary": " ; ".join(reasons_low + reasons_high),
    }
