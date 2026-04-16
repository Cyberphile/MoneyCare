from __future__ import annotations

from collections import defaultdict


def analytics_payload(transactions: list[dict], reports: list[dict], monthly_income: float) -> dict:
    category_totals = defaultdict(float)
    by_month_exp = defaultdict(float)
    by_month_category = defaultdict(lambda: defaultdict(float))

    for tx in transactions:
        amt = float(tx["amount"])
        month = tx["tx_date"][:7]
        cat = tx.get("category", "other")
        if amt < 0:
            value = abs(amt)
            category_totals[cat] += value
            by_month_exp[month] += value
            by_month_category[month][cat] += value

    total_spend = sum(category_totals.values())
    spending_distribution = [
        {"category": cat, "amount": round(val, 2), "share": round(val / total_spend, 4) if total_spend else 0}
        for cat, val in sorted(category_totals.items(), key=lambda x: x[1], reverse=True)
    ]

    savings_vs_expenses = []
    for month, exp in sorted(by_month_exp.items()):
        savings = max(monthly_income - exp, 0)
        savings_vs_expenses.append(
            {
                "month": month,
                "expenses": round(exp, 2),
                "savings": round(savings, 2),
            }
        )

    # Deduplicate trend points by (timestamp, score) while preserving order.
    seen = set()
    score_trend = []
    for r in reports:
        point = {
            "created_at": r["created_at"],
            "score": r["report"]["score"],
            "risk_level": r["report"]["risk_level"],
        }
        key = (point["created_at"], point["score"])
        if key in seen:
            continue
        seen.add(key)
        score_trend.append(point)

    category_monthly_table: list[dict] = []
    for month in sorted(by_month_category.keys()):
        cats = by_month_category[month]
        total = sum(cats.values())
        for cat, amount in sorted(cats.items(), key=lambda x: x[1], reverse=True):
            category_monthly_table.append(
                {
                    "month": month,
                    "category": cat,
                    "amount": round(amount, 2),
                    "share": round(amount / total, 4) if total else 0,
                }
            )

    return {
        "spending_distribution": spending_distribution,
        "category_wise_spending": spending_distribution,
        "savings_vs_expenses_trend": savings_vs_expenses,
        "score_trend": score_trend,
        "category_monthly_table": category_monthly_table,
    }
