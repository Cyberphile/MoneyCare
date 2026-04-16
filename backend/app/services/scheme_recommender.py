from __future__ import annotations

from typing import Any


SCHEME_CATALOG = [
    {
        "name": "Recurring Deposit (RD)",
        "type": "goal_savings",
        "risk_level": "low",
        "min_horizon_months": 1,
        "max_horizon_months": 36,
        "goal_tags": {"emergency", "travel", "device", "short_term", "general"},
        "why": "Useful for disciplined monthly saving toward short-term goals.",
    },
    {
        "name": "Liquid Fund",
        "type": "goal_savings",
        "risk_level": "low",
        "min_horizon_months": 1,
        "max_horizon_months": 24,
        "goal_tags": {"emergency", "short_term", "general"},
        "why": "Improves liquidity while keeping funds accessible for near-term goals.",
    },
    {
        "name": "Public Provident Fund (PPF)",
        "type": "government_scheme",
        "risk_level": "low",
        "min_horizon_months": 60,
        "max_horizon_months": 999,
        "goal_tags": {"retirement", "wealth", "tax_saving", "education", "general"},
        "why": "Government-backed long-term saving option with tax efficiency.",
    },
    {
        "name": "National Pension System (NPS)",
        "type": "government_scheme",
        "risk_level": "medium",
        "min_horizon_months": 60,
        "max_horizon_months": 999,
        "goal_tags": {"retirement", "tax_saving", "wealth"},
        "why": "Suitable for retirement-focused investors who want a structured long-term product.",
    },
    {
        "name": "Sukanya Samriddhi Yojana",
        "type": "government_scheme",
        "risk_level": "low",
        "min_horizon_months": 60,
        "max_horizon_months": 999,
        "goal_tags": {"education", "child"},
        "why": "Government-backed long-term scheme for girl child education and future planning.",
    },
    {
        "name": "ELSS Mutual Fund SIP",
        "type": "investment_strategy",
        "risk_level": "medium",
        "min_horizon_months": 36,
        "max_horizon_months": 999,
        "goal_tags": {"tax_saving", "wealth", "education", "general"},
        "why": "Combines tax-saving with equity exposure for long-term growth.",
    },
    {
        "name": "Index Fund SIP",
        "type": "investment_strategy",
        "risk_level": "medium",
        "min_horizon_months": 36,
        "max_horizon_months": 999,
        "goal_tags": {"wealth", "retirement", "education", "general"},
        "why": "Low-cost diversified strategy suitable for long-term wealth creation.",
    },
    {
        "name": "Balanced / Hybrid Mutual Fund SIP",
        "type": "investment_strategy",
        "risk_level": "medium",
        "min_horizon_months": 24,
        "max_horizon_months": 120,
        "goal_tags": {"general", "travel", "education", "wealth"},
        "why": "Useful when the user wants some growth but lower volatility than pure equity.",
    },
    {
        "name": "Debt Fund or Short-Term Debt Allocation",
        "type": "investment_strategy",
        "risk_level": "low",
        "min_horizon_months": 12,
        "max_horizon_months": 48,
        "goal_tags": {"emergency", "device", "travel", "short_term", "general"},
        "why": "Supports capital preservation for near-term goals better than pure equity exposure.",
    },
]


def _goal_tags(title: str) -> set[str]:
    text = (title or "").lower()
    tags = {"general"}
    if "emergency" in text:
        tags.add("emergency")
    if "travel" in text:
        tags.add("travel")
    if "device" in text or "laptop" in text or "phone" in text:
        tags.add("device")
        tags.add("short_term")
    if "retire" in text:
        tags.add("retirement")
    if "tax" in text:
        tags.add("tax_saving")
    if "education" in text or "study" in text or "college" in text:
        tags.add("education")
    if "child" in text or "daughter" in text:
        tags.add("child")
    if "wealth" in text or "investment" in text:
        tags.add("wealth")
    return tags


def recommend_goal_strategies(summary: dict[str, Any], goal_plans: list[dict], report: dict[str, Any]) -> list[dict]:
    income = float(summary.get("income", 0))
    expenses = float(summary.get("expenses", 0))
    savings = float(summary.get("savings", 0))
    surplus = max(income - expenses, 0)
    age = int(summary.get("age")) if summary.get("age") is not None else None
    tax_saving_preference = bool(summary.get("tax_saving_preference", False))
    risk_level = report.get("risk_level", "medium")
    emergency_months = float(summary.get("emergency_fund_months", 0))
    recs: list[dict] = []

    for goal in goal_plans:
        title = goal.get("title", "Goal")
        target = float(goal.get("target_amount") or 0)
        remaining = float(goal.get("remaining_amount") or 0)
        estimated_months = goal.get("estimated_months")
        tags = _goal_tags(title)

        if remaining <= 0:
            recs.append(
                {
                    "goal_title": title,
                    "status": "achieved",
                    "recommended_option": "Goal already achieved",
                    "option_type": "status",
                    "suitability": "high",
                    "monthly_contribution": 0,
                    "estimated_months": 0,
                    "why_recommended": "Current savings already meet the goal amount.",
                    "strategy_notes": ["Maintain the achieved amount separately so it is not spent unintentionally."],
                }
            )
            continue

        horizon = estimated_months if estimated_months is not None else 999
        monthly_needed = round(remaining / max(horizon, 1), 2) if horizon != 999 else round(remaining / 12, 2)

        matches = []
        for scheme in SCHEME_CATALOG:
            if not tags.intersection(scheme["goal_tags"]):
                continue
            if not (scheme["min_horizon_months"] <= horizon <= scheme["max_horizon_months"]):
                continue
            if tax_saving_preference and "tax_saving" in tags:
                if scheme["name"] not in {"Public Provident Fund (PPF)", "National Pension System (NPS)", "ELSS Mutual Fund SIP"}:
                    continue
            if risk_level == "high" and scheme["risk_level"] == "medium" and emergency_months < 3:
                continue
            if age is not None and age >= 50 and scheme["name"] in {"Index Fund SIP", "ELSS Mutual Fund SIP"} and horizon < 120:
                continue
            if age is not None and age < 30 and scheme["name"] == "National Pension System (NPS)" and "retirement" not in tags:
                continue
            matches.append(scheme)

        if not matches:
            fallback_name = "Recurring Deposit (RD)" if horizon <= 24 else "Index Fund SIP"
            recs.append(
                {
                    "goal_title": title,
                    "status": "active",
                    "recommended_option": fallback_name,
                    "option_type": "fallback_strategy",
                    "suitability": "medium",
                    "monthly_contribution": min(monthly_needed, surplus) if surplus else monthly_needed,
                    "estimated_months": estimated_months,
                    "why_recommended": "Chosen as a simple fallback based on time horizon and current financial capacity.",
                    "strategy_notes": [
                        "Increase monthly contribution whenever surplus improves.",
                        "Review this goal after the next checkup cycle.",
                    ],
                }
            )
            continue

        selected = matches[0]
        if risk_level == "low":
            for scheme in matches:
                if scheme["risk_level"] == "low":
                    selected = scheme
                    break
        elif risk_level == "medium":
            for scheme in matches:
                if tax_saving_preference and scheme["name"] in {"Public Provident Fund (PPF)", "National Pension System (NPS)", "ELSS Mutual Fund SIP"}:
                    selected = scheme
                    break
                if scheme["type"] in {"government_scheme", "investment_strategy"}:
                    selected = scheme
                    break

        strategy_notes = []
        if monthly_needed > surplus and surplus > 0:
            strategy_notes.append(
                f"Current surplus may be insufficient. Try increasing monthly surplus by about {round(monthly_needed - surplus, 2)}."
            )
        elif surplus <= 0:
            strategy_notes.append("Current monthly surplus is weak, so first improve income-expense balance.")

        if selected["name"] in {"Public Provident Fund (PPF)", "National Pension System (NPS)", "ELSS Mutual Fund SIP"}:
            strategy_notes.append("This is more suitable for long-term goals, not near-term cash needs.")
        if selected["name"] == "Recurring Deposit (RD)" and emergency_months < 3:
            strategy_notes.append("Prioritize liquidity until emergency savings are comfortable.")
        if tax_saving_preference and selected["name"] in {"Public Provident Fund (PPF)", "National Pension System (NPS)", "ELSS Mutual Fund SIP"}:
            strategy_notes.append("Selected partly because tax-saving preference is enabled in your profile.")
        if age is not None:
            if age >= 50:
                strategy_notes.append("Age profile slightly favors capital-preservation or retirement-oriented options.")
            elif age < 30 and selected["type"] == "investment_strategy":
                strategy_notes.append("Age profile allows a longer horizon, so growth-oriented options remain suitable.")

        recs.append(
            {
                "goal_title": title,
                "status": "active",
                "recommended_option": selected["name"],
                "option_type": selected["type"],
                "suitability": "high" if monthly_needed <= max(surplus, 1) else "medium",
                "monthly_contribution": min(monthly_needed, surplus) if surplus else monthly_needed,
                "estimated_months": estimated_months,
                "why_recommended": selected["why"],
                "strategy_notes": strategy_notes
                or [
                    f"Aim to allocate around {round(min(monthly_needed, surplus) if surplus else monthly_needed, 2)} per month toward this goal.",
                    "Review this plan every month using updated checkup results.",
                ],
                "target_amount": target,
                "remaining_amount": remaining,
            }
        )

    return recs
