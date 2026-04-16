from __future__ import annotations

import json
from typing import Any

from app.schemas import FinancialHealthReport, MonthlySnapshot, Recommendation
from app.services.financial_scoring import calculate_rule_based_score, explain_score
from app.services.llm_client import call_llm, safe_json_loads
from app.services.ml_pipeline import predict as predict_ml
from app.services.recommendation_engine import (
    build_recommendations_context,
    compute_category_spend_share,
    goal_projection,
)
from app.services.scheme_recommender import recommend_goal_strategies


def risk_from_score(score: int) -> str:
    if score >= 75:
        return "low"
    if score >= 45:
        return "medium"
    return "high"


def _rule_report(summary: dict[str, Any], transactions: list[dict]) -> tuple[FinancialHealthReport, dict, dict, list[dict], list[dict]]:
    income = float(summary["income"])
    expenses = float(summary["expenses"])
    debt = float(summary["debt"])
    savings = float(summary["savings"])
    savings_rate = 0.0 if income <= 0 else round((income - expenses) / income, 3)

    rule_bundle = calculate_rule_based_score(summary, transactions)
    category_share = compute_category_spend_share(transactions)
    rec_context = build_recommendations_context(summary, rule_bundle, category_share)

    recs = [Recommendation(**r) for r in rec_context]
    if not recs:
        recs = [
            Recommendation(
                title="Maintain healthy budgeting discipline",
                priority="low",
                impact="Helps preserve strong financial health over time.",
                action_steps=["Review your budget monthly.", "Increase long-term investments gradually."],
            )
        ]

    key_issues: list[str] = []
    if expenses > income:
        key_issues.append("Monthly expenses exceed monthly income.")
    if debt > income * 0.8:
        key_issues.append("Debt level is high relative to annual income.")
    if savings < expenses * 3:
        key_issues.append("Emergency savings are below 3 months of expenses.")
    if not key_issues:
        key_issues.append("Financial position is stable with scope for optimization.")

    report = FinancialHealthReport(
        score=rule_bundle["rule_based_score"],
        risk_level=risk_from_score(rule_bundle["rule_based_score"]),
        key_issues=key_issues,
        recommendations=recs,
        monthly_snapshot=MonthlySnapshot(
            income=income,
            expenses=expenses,
            debt=debt,
            savings=savings,
            savings_rate=savings_rate,
        ),
    )
    explain = explain_score(rule_bundle)
    goals = goal_projection(summary)
    scheme_recommendations = recommend_goal_strategies(summary, goals, report.model_dump(mode="json"))
    return report, rule_bundle, explain, goals, scheme_recommendations


def llm_prompt(summary: dict[str, Any]) -> str:
    return (
        "Create a structured financial health JSON. "
        "Use fields: score (0-100), risk_level (low|medium|high), key_issues (string[]), "
        "recommendations ([{title, priority(high|medium|low), impact, action_steps:string[]}]), "
        "monthly_snapshot ({income, expenses, debt, savings, savings_rate}).\n"
        f"Input summary: {json.dumps(summary)}"
    )


def generate_report(summary: dict[str, Any], transactions: list[dict]) -> tuple[FinancialHealthReport, float, str, dict[str, Any] | None, dict, dict, list[dict], list[dict]]:
    warning = "AI-generated insights. This is not financial advice."

    rule_report, rule_bundle, explain, goals, scheme_recommendations = _rule_report(summary, transactions)

    try:
        ml_insights = predict_ml(summary)
    except Exception:
        ml_insights = None

    final_report = rule_report
    confidence = 0.7

    try:
        llm_summary = dict(summary)
        llm_summary["rule_based_score"] = rule_bundle["rule_based_score"]
        llm_summary["explainability"] = explain
        if ml_insights:
            llm_summary["ml_prediction"] = ml_insights

        parsed = safe_json_loads(call_llm(llm_prompt(llm_summary)))
        llm_report = FinancialHealthReport.model_validate(parsed)

        rule_score = rule_bundle["rule_based_score"]
        ml_score = ml_insights["score"] if ml_insights else rule_score
        llm_score = llm_report.score

        blended = int(round((rule_score * 0.45) + (ml_score * 0.35) + (llm_score * 0.2)))
        llm_report.score = max(0, min(100, blended))
        llm_report.risk_level = risk_from_score(llm_report.score)
        final_report = llm_report
        confidence = 0.84 if ml_insights else 0.76
    except Exception:
        if ml_insights:
            blended = int(round((rule_bundle["rule_based_score"] * 0.6) + (ml_insights["score"] * 0.4)))
            final_report.score = blended
            final_report.risk_level = risk_from_score(blended)
            confidence = 0.72

    scheme_recommendations = recommend_goal_strategies(summary, goals, final_report.model_dump(mode="json"))
    return final_report, confidence, warning, ml_insights, rule_bundle, explain, goals, scheme_recommendations
