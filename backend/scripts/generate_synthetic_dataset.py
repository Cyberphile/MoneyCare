from __future__ import annotations

import csv
from pathlib import Path
import sys

import numpy as np

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.services.ml_pipeline import SyntheticSample, _risk_from_score, _score_formula


OUTPUT_PATH = Path(__file__).resolve().parents[1] / "data" / "synthetic_financial_dataset.csv"


def build_rows(n: int = 18_000, random_state: int = 108) -> list[SyntheticSample]:
    rng = np.random.default_rng(random_state)
    rows: list[SyntheticSample] = []

    for _ in range(n):
        income = float(rng.uniform(15000, 350000))
        expense_ratio = float(rng.uniform(0.3, 1.25))
        expenses = float(max(4500, income * expense_ratio))

        debt_multiplier = float(rng.choice([0.0, 0.3, 0.8, 2.0, 6.0, 12.0], p=[0.06, 0.18, 0.28, 0.23, 0.18, 0.07]))
        debt = float(rng.uniform(0, income * max(debt_multiplier, 0.2)))
        savings = float(rng.uniform(0, income * rng.uniform(0.05, 18.0)))
        emergency = float(rng.uniform(0, 12))

        tx_count = int(rng.integers(15, 260))
        tx_inflow = float(income * rng.uniform(0.8, 1.4))
        tx_outflow = float(expenses * rng.uniform(0.78, 1.35))

        fixed_obligation_ratio = float(rng.uniform(0.12, 0.88))
        discretionary_ratio = float(rng.uniform(0.08, 0.62))
        income_stability = float(rng.uniform(0.01, 0.55))
        net_cashflow_trend = float(rng.uniform(-1.0, 1.0))

        if expense_ratio > 1:
            net_cashflow_trend = min(net_cashflow_trend, float(rng.uniform(-1.0, -0.1)))
        if emergency > 6 and savings > income * 4:
            net_cashflow_trend = max(net_cashflow_trend, float(rng.uniform(0.0, 1.0)))

        noise = int(rng.normal(0, 4.2))
        score = max(
            0,
            min(
                100,
                _score_formula(
                    income,
                    expenses,
                    debt,
                    savings,
                    emergency,
                    fixed_obligation_ratio,
                    discretionary_ratio,
                    income_stability,
                    net_cashflow_trend,
                ) + noise,
            ),
        )
        risk = _risk_from_score(score)

        rows.append(
            SyntheticSample(
                income=round(income, 2),
                expenses=round(expenses, 2),
                debt=round(debt, 2),
                savings=round(savings, 2),
                emergency_fund_months=round(emergency, 2),
                tx_inflow=round(tx_inflow, 2),
                tx_outflow=round(tx_outflow, 2),
                tx_count=tx_count,
                fixed_obligation_ratio=round(fixed_obligation_ratio, 4),
                discretionary_ratio=round(discretionary_ratio, 4),
                income_stability=round(income_stability, 4),
                net_cashflow_trend=round(net_cashflow_trend, 4),
                score=score,
                risk_level=risk,
            )
        )

    return rows


def write_csv(rows: list[SyntheticSample]) -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "income",
                "expenses",
                "debt",
                "savings",
                "emergency_fund_months",
                "tx_inflow",
                "tx_outflow",
                "tx_count",
                "fixed_obligation_ratio",
                "discretionary_ratio",
                "income_stability",
                "net_cashflow_trend",
                "score",
                "risk_level",
            ],
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(row.__dict__)


if __name__ == "__main__":
    rows = build_rows()
    write_csv(rows)
    print(f"Wrote {len(rows)} rows to {OUTPUT_PATH}")
