from __future__ import annotations

import json
import logging
from typing import Any

from app.services.llm_client import call_llm_text_with_retry, llm_available

logger = logging.getLogger(__name__)


def _fallback_reply(user_message: str, context: dict[str, Any]) -> str:
    message = user_message.lower()
    latest = context.get("latest_report") or {}
    profile = context.get("profile_summary") or {}
    score_history = context.get("score_history") or []
    transaction_summary = context.get("transaction_summary") or {}
    recent_categories = transaction_summary.get("top_spending_categories") or []
    recent_goals = context.get("goals") or []
    score = latest.get("score")
    risk = latest.get("risk_level")
    key_issues = latest.get("key_issues") or []
    recs = latest.get("recommendations") or []
    income = float(profile.get("income") or 0)
    expenses = float(profile.get("expenses") or 0)
    debt = float(profile.get("debt") or 0)
    emergency_months = float(profile.get("emergency_fund_months") or 0)
    monthly_surplus = income - expenses
    debt_to_income = debt / max(income * 12, 1.0)
    recent_trend = score_history[-3:] if score_history else []
    strongest_category = recent_categories[0] if recent_categories else None

    top_issue = key_issues[0] if key_issues else None
    top_rec = recs[0]["title"] if recs and isinstance(recs[0], dict) and recs[0].get("title") else None

    if "month" in message and ("increase my score" in message or "improve my score" in message):
        if monthly_surplus <= 0:
            return (
                "Direct answer: not soon at the current pace. "
                "Why based on your data: your monthly surplus is weak, so score improvement will be slow until cashflow improves. "
                "Next step: create a stable positive surplus for 2 to 3 months, then run checkup again."
            )
        if emergency_months < 3 or debt_to_income > 0.4:
            return (
                "Direct answer: roughly 2 to 4 months if you stay consistent. "
                "Why based on your data: emergency savings and debt pressure are still limiting your score. "
                "Next step: follow the top recommendation every month and review your score after 60 to 90 days."
            )
        return (
            "Direct answer: around 1 to 3 months for moderate improvement. "
            "Why based on your data: your surplus is positive and the remaining issues are more manageable. "
            "Next step: keep spending controlled and maintain the same surplus discipline."
        )

    if "credit card" in message:
        if monthly_surplus <= 0 or emergency_months < 3:
            return (
                "Direct answer: avoid a new credit card right now. "
                "Why based on your data: your emergency buffer or monthly surplus is not strong enough, so a new credit line adds risk. "
                "Next step: build cash buffer first, then consider a low-fee card only if you can clear the bill fully every month."
            )
        if debt_to_income > 0.45:
            return (
                "Direct answer: avoid a new credit card for now. "
                "Why based on your data: your debt burden is still meaningful and reducing debt will help more than adding another credit line. "
                "Next step: lower debt first, then if needed take only a low-fee card for planned spending."
            )
        return (
            "Direct answer: it can be reasonable, but only with discipline. "
            "Why based on your data: your finances can support a card if you want rewards or tracking, not extra spending power. "
            "Next step: choose a low-fee card, keep utilization low, and pay in full every month."
        )

    if "loan" in message or "borrow" in message:
        if monthly_surplus <= 0 or debt_to_income > 0.5:
            return (
                "Direct answer: a new loan is risky right now. "
                "Why based on your data: your surplus and debt load do not leave much room for another obligation. "
                "Next step: improve surplus and lower current debt before taking any new loan unless it is essential."
            )
        return (
            "Direct answer: only if the purpose is essential. "
            "Why based on your data: your profile can handle a loan only if the EMI still leaves a healthy monthly buffer. "
            "Next step: compare rates, keep tenure reasonable, and check fixed-obligation ratio before deciding."
        )

    if "buy" in message or "purchase" in message:
        if monthly_surplus <= 0:
            return (
                "Direct answer: postpone the purchase. "
                "Why based on your data: your monthly surplus is weak, so a new discretionary expense can hurt stability. "
                "Next step: buy only if essential, otherwise wait until savings are set aside first."
            )
        if emergency_months < 3:
            return (
                "Direct answer: delay it for now. "
                "Why based on your data: liquidity matters more because your emergency fund is still below a comfortable level. "
                "Next step: strengthen emergency savings first and revisit the purchase later."
            )
        return (
            "Direct answer: yes, but only if it is planned. "
            "Why based on your data: your profile can absorb a purchase if it does not break savings discipline for the next few months. "
            "Next step: check whether the cost still leaves your monthly surplus intact."
        )

    if "invest" in message or "sip" in message or "mutual fund" in message:
        if emergency_months < 3:
            return (
                "Direct answer: not aggressively yet. "
                "Why based on your data: emergency savings should be stronger before taking more market risk. "
                "Next step: build the safety buffer first, then start a disciplined SIP."
            )
        return (
            "Direct answer: yes, regular investing can make sense. "
            "Why based on your data: your emergency fund and monthly surplus are stable enough for systematic investing. "
            "Next step: prefer diversified SIPs and continue debt reduction if interest cost is high."
        )

    if (
        "how many months" in message
        and ("save" in message or "fund" in message or "emergency" in message)
    ):
        target_months = 6 if emergency_months < 6 else round(emergency_months, 1)
        if expenses <= 0:
            return (
                "Direct answer: I cannot estimate the fund target yet. "
                "Why based on your data: monthly expenses are missing, so emergency-fund sizing is incomplete. "
                "Next step: save your profile with realistic expenses and run the checkup again."
            )
        monthly_fund_target = round(expenses * target_months, 2)
        return (
            f"Direct answer: aim for about {target_months} months of essential expenses. "
            f"Why based on your data: with monthly expenses around {round(expenses, 2)}, that means roughly {monthly_fund_target} as an emergency fund target. "
            "Next step: build it gradually using monthly surplus and review again after the next checkup."
        )

    if "what should i do" in message or "guide me" in message or "what next" in message:
        pieces: list[str] = []
        if top_issue:
            pieces.append(f"your first priority is {top_issue.lower()}")
        if strongest_category and strongest_category.get("category"):
            pieces.append(
                f"your highest recent spending category is {strongest_category['category'].replace('_', ' ')}"
            )
        if recent_goals:
            pieces.append(f"your active goal is {recent_goals[0].get('title', 'your current financial goal')}")
        if pieces:
            return (
                "Direct answer: focus on the next highest-impact change, not everything at once. "
                f"Why based on your data: {', '.join(pieces)}. "
                "Next step: keep one monthly action target and run checkup again after 30 days."
            )

    if "wrong" in message or "doing wrong" in message:
        if key_issues:
            issue_lines = "; ".join(key_issues[:3])
            return (
                f"Direct answer: a few things are holding you back. Why based on your data: {issue_lines}. "
                "Next step: focus on the highest-impact issue first this month."
            )
        return (
            "Direct answer: I need a fresh checkup to answer that well. "
            "Why based on your data: there is no recent issue summary available. "
            "Next step: run checkup once and ask again."
        )

    if "improve" in message or "increase score" in message:
        if top_rec:
            return (
                f"Direct answer: start with {top_rec}. "
                "Why based on your data: that is the fastest current lever for improving your score. "
                "Next step: reduce fixed obligations and discretionary spending while protecting monthly surplus."
            )
        return (
            "Direct answer: reduce obligations and unnecessary spending first. "
            "Why based on your data: those usually move the score fastest when surplus is limited. "
            "Next step: set one spending target and review again next month."
        )

    if "debt" in message:
        return (
            "Direct answer: prioritize high-interest debt first. "
            "Why based on your data: debt pressure reduces flexibility and slows score improvement. "
            "Next step: keep EMI manageable and avoid new unnecessary borrowing."
        )

    if "budget" in message:
        return (
            "Direct answer: use category budgets with weekly limits. "
            "Why based on your data: spending control works better when food, shopping, and transport are tracked separately. "
            "Next step: set weekly caps and review actuals every weekend."
        )

    if "built emergency" in message or "emergency" in message:
        if key_issues:
            non_emergency = [k for k in key_issues if "emergency" not in k.lower()]
            if non_emergency:
                return (
                    "Direct answer: good, then move to the next bottleneck. "
                    f"Why based on your data: after emergency savings, the next issue is {non_emergency[0]}. "
                    "Next step: prioritize that if you want the score to improve further."
                )
        return (
            "Direct answer: good progress. "
            "Why based on your data: emergency savings are less of a problem now, so the next limit is debt ratio or fixed obligations. "
            "Next step: work on the next biggest drag in your checkup."
        )

    if recent_trend and score is not None and ("trend" in message or "history" in message or "past" in message):
        previous = recent_trend[-2]["score"] if len(recent_trend) >= 2 else score
        direction = "improving" if score > previous else "flat" if score == previous else "declining"
        return (
            f"Direct answer: your recent score trend is {direction}. "
            f"Why based on your data: latest score is {score}, compared with {previous} previously. "
            "Next step: use key issues and category spending to decide the next one-month correction."
        )

    if score is not None:
        if top_issue:
            return (
                f"Direct answer: your latest score is {score} ({risk}). "
                f"Why based on your data: the biggest current issue is {top_issue}. "
                "Next step: address that first, then rerun checkup after a few weeks."
            )
        return (
            f"Direct answer: your latest score is {score} ({risk}). "
            "Why based on your data: your profile is stable but still has room for optimization. "
            "Next step: follow the top recommendation and track the next monthly checkup."
        )
    return (
        "Direct answer: I need more financial context to guide you properly. "
        "Why based on your data: there is no saved profile or checkup data yet. "
        "Next step: save profile, upload transactions, and run one checkup."
    )


def build_chat_context(
    summary: dict,
    latest_report: dict | None,
    recent_messages: list[dict],
    score_history: list[dict] | None = None,
    transactions: list[dict] | None = None,
) -> dict:
    compact_history = [
        {"role": m.get("role"), "message": m.get("message", "")[:280]} for m in recent_messages[-6:]
    ]

    tx_rows = transactions or []
    spend_rows = [tx for tx in tx_rows if float(tx.get("amount") or 0) < 0]
    top_categories: dict[str, float] = {}
    for tx in spend_rows:
        category = tx.get("category") or "other"
        top_categories[category] = top_categories.get(category, 0.0) + abs(float(tx.get("amount") or 0))

    top_spending_categories = [
        {"category": name, "amount": round(amount, 2)}
        for name, amount in sorted(top_categories.items(), key=lambda item: item[1], reverse=True)[:5]
    ]
    recent_transactions = [
        {
            "date": tx.get("tx_date"),
            "description": tx.get("description"),
            "amount": tx.get("amount"),
            "category": tx.get("category"),
        }
        for tx in tx_rows[-8:]
    ]

    return {
        "profile_summary": {
            "income": summary.get("income"),
            "expenses": summary.get("expenses"),
            "debt": summary.get("debt"),
            "savings": summary.get("savings"),
            "emergency_fund_months": summary.get("emergency_fund_months"),
            "advanced_features": summary.get("advanced_features", {}),
        },
        "goals": summary.get("goals", []),
        "transaction_summary": {
            "overview": summary.get("transaction_overview", {}),
            "top_spending_categories": top_spending_categories,
            "recent_transactions": recent_transactions,
        },
        "latest_report": latest_report,
        "score_history": score_history or [],
        "recent_chat": compact_history,
    }


def ask_financial_assistant(user_message: str, context: dict) -> dict[str, str | None]:
    warning = "This assistant is educational and not financial advice."

    system_prompt = (
        "You are Money Care's personalized financial advisor inside a fintech prototype. "
        "Answer the exact question asked. Use the supplied financial context, past score history, goals, and transaction patterns. "
        "Do not ignore the question and do not just restate the latest score. "
        "If the user asks for a timeline, estimate cautiously using available context and say what assumption drives the estimate. "
        "Use this structure exactly: Direct answer:, Why based on your data:, Next step:. "
        "Keep it practical, safe, and under 170 words. Mention India-relevant options only when suitable. "
        "Never claim guaranteed returns."
    )

    user_prompt = (
        f"User question: {user_message}\n"
        f"Context JSON: {json.dumps(context)}\n"
        f"Always include this caution naturally once: {warning}"
    )

    try:
        response = call_llm_text_with_retry(system_prompt, user_prompt, retries=1)
        if response:
            return {"reply": response, "mode": "llm", "error": None}
        return {"reply": _fallback_reply(user_message, context), "mode": "fallback", "error": "Empty LLM response"}
    except Exception as exc:
        logger.exception("Falling back for chat request: %s", exc)
        return {"reply": _fallback_reply(user_message, context), "mode": "fallback", "error": str(exc)}


def chat_mode_status() -> dict[str, bool | str | None]:
    available = llm_available()
    return {
        "llm_available": available,
        "mode": "llm" if available else "fallback",
        "response_mode": None,
    }
