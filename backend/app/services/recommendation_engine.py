from __future__ import annotations

from collections import defaultdict


def build_recommendations_context(summary: dict, rule_bundle: dict, category_spend: dict[str, float]) -> list[dict]:
    income = float(summary["income"])
    expenses = float(summary["expenses"])
    debt = float(summary["debt"])
    savings = float(summary["savings"])
    emergency = float(summary["emergency_fund_months"])

    expense_ratio = expenses / max(income, 1)
    debt_ratio = debt / max(income * 12, 1)
    savings_rate = (income - expenses) / max(income, 1)
    derived = rule_bundle.get("derived_metrics", {})
    fixed_obligation_ratio = float(derived.get("fixed_obligation_ratio", 0))
    discretionary_ratio = float(derived.get("discretionary_ratio", 0))
    net_cashflow_trend = float(derived.get("net_cashflow_trend", 0))

    recs: list[dict] = []

    if expense_ratio > 0.8:
        recs.append(
            {
                "title": "Set category budgets for next 30 days",
                "priority": "high",
                "impact": "Can quickly reduce expense pressure.",
                "action_steps": [
                    "Apply a 50/30/20 budgeting framework.",
                    "Cap top 2 spending categories by 15%.",
                ],
            }
        )

    if debt_ratio > 0.5:
        recs.append(
            {
                "title": "Prioritize debt repayment strategy",
                "priority": "high",
                "impact": "Lower debt ratio improves long-term score and liquidity.",
                "action_steps": [
                    "Use debt avalanche for high-interest liabilities.",
                    "Increase EMI by 10% from monthly surplus.",
                ],
            }
        )

    if fixed_obligation_ratio > 0.55:
        recs.append(
            {
                "title": "Reduce fixed-obligation pressure",
                "priority": "high",
                "impact": "Lower fixed commitments improves monthly flexibility.",
                "action_steps": [
                    "Refinance high-interest EMIs where possible.",
                    "Review rent-to-income ratio and renegotiate recurring bills.",
                ],
            }
        )

    if discretionary_ratio > 0.35:
        recs.append(
            {
                "title": "Trim discretionary spending categories",
                "priority": "medium",
                "impact": "Can increase surplus without affecting essentials.",
                "action_steps": [
                    "Set category caps for food, entertainment, and travel.",
                    "Use weekly spending alerts for non-essential categories.",
                ],
            }
        )

    if net_cashflow_trend < -0.2:
        recs.append(
            {
                "title": "Correct negative cashflow trend early",
                "priority": "high",
                "impact": "Prevents gradual financial stress from compounding.",
                "action_steps": [
                    "Cut 10% of variable spending this month.",
                    "Route all income to one account and track daily run-rate.",
                ],
            }
        )

    if savings_rate < 0.2:
        recs.append(
            {
                "title": "Increase automated savings contribution",
                "priority": "medium",
                "impact": "Improves emergency readiness and financial stability.",
                "action_steps": [
                    "Set auto-transfer on salary day.",
                    "Target 20% savings rate over next 3 months.",
                ],
            }
        )

    if emergency < 3:
        recs.append(
            {
                "title": "Build emergency fund to 6 months",
                "priority": "high",
                "impact": "Reduces shock risk from job or medical events.",
                "action_steps": [
                    "Open recurring deposit (RD) for disciplined saving.",
                    "Consider PMJJBY / PMSBY for low-cost risk cover in India.",
                ],
            }
        )

    if category_spend.get("food", 0) > 0.3:
        recs.append(
            {
                "title": "Optimize food spending",
                "priority": "medium",
                "impact": "Reducing food overspend can free up monthly surplus.",
                "action_steps": [
                    "Set weekly food cap and track dining-out separately.",
                    "Review food spending every Sunday.",
                ],
            }
        )

    if savings > 0 and debt_ratio < 0.4:
        recs.append(
            {
                "title": "Use tax-efficient long-term investment options",
                "priority": "low",
                "impact": "Potentially improves long-term wealth and tax efficiency.",
                "action_steps": [
                    "Review ELSS/PPF/NPS allocation based on risk profile.",
                    "Set annual rebalancing reminder.",
                ],
            }
        )

    return recs


def goal_projection(summary: dict) -> list[dict]:
    goals = summary.get("goals", [])
    savings = float(summary.get("savings", 0))
    monthly_surplus = max(float(summary.get("income", 0)) - float(summary.get("expenses", 0)), 0)

    projections: list[dict] = []
    for goal in goals:
        target = float(goal.get("target_amount") or 0)
        remaining = max(target - savings, 0)
        if remaining <= 0:
            months = 0
        elif monthly_surplus <= 0:
            months = None
        else:
            months = int((remaining / monthly_surplus) + 0.999)

        projections.append(
            {
                "title": goal.get("title", "Goal"),
                "target_amount": target,
                "current_savings": savings,
                "remaining_amount": remaining,
                "estimated_months": months,
            }
        )

    return projections


def compute_category_spend_share(transactions: list[dict]) -> dict[str, float]:
    spend = defaultdict(float)
    total = 0.0
    for tx in transactions:
        amount = float(tx["amount"])
        if amount < 0:
            cat = tx.get("category", "other")
            spend[cat] += abs(amount)
            total += abs(amount)

    if total <= 0:
        return {}
    return {k: round(v / total, 4) for k, v in spend.items()}
