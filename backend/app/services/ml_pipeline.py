from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error
from sklearn.model_selection import train_test_split

from app.config import settings


MODEL_DIR = Path(settings.model_dir)
CLASSIFIER_PATH = MODEL_DIR / "risk_classifier.joblib"
REGRESSOR_PATH = MODEL_DIR / "score_regressor.joblib"
META_PATH = MODEL_DIR / "model_metadata.json"
DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SYNTHETIC_DATASET_PATH = DATA_DIR / "synthetic_financial_dataset.csv"
REAL_WORLD_CANDIDATES = [
    DATA_DIR / "default of credit card clients.xls",
    DATA_DIR / "default_of_credit_card_clients.xls",
    DATA_DIR / "default_of_credit_card_clients.xlsx",
    DATA_DIR / "default_of_credit_card_clients.csv",
    DATA_DIR / "UCI_Credit_Card.csv",
]


@dataclass
class SyntheticSample:
    income: float
    expenses: float
    debt: float
    savings: float
    emergency_fund_months: float
    tx_inflow: float
    tx_outflow: float
    tx_count: int
    fixed_obligation_ratio: float
    discretionary_ratio: float
    income_stability: float
    net_cashflow_trend: float
    score: int
    risk_level: str


def _risk_from_score(score: int) -> str:
    if score >= 75:
        return "low"
    if score >= 45:
        return "medium"
    return "high"


def _score_formula(
    income: float,
    expenses: float,
    debt: float,
    savings: float,
    emergency: float,
    fixed_obligation_ratio: float,
    discretionary_ratio: float,
    income_stability: float,
    net_cashflow_trend: float,
) -> int:
    if income <= 0:
        return 20

    savings_rate = max(0.0, (income - expenses) / income)
    debt_ratio = debt / max(income * 12, 1.0)

    base = 45
    base += savings_rate * 28
    base += min(savings / max(income, 1), 6) * 2
    base += min(emergency * 1.5, 10)
    base += max(0.0, (1 - fixed_obligation_ratio / 0.65)) * 8
    base += max(0.0, (1 - discretionary_ratio / 0.45)) * 5
    base += max(0.0, (1 - income_stability / 0.35)) * 3
    base += max(-1.0, min(1.0, net_cashflow_trend)) * 3

    penalties = min(debt_ratio * 50, 32)
    penalties += 8 if expenses > income else 0

    score = int(round(base - penalties))
    return max(0, min(100, score))


def _sample_training_data(n: int = 1700, random_state: int = 42) -> list[SyntheticSample]:
    rng = np.random.default_rng(random_state)
    samples: list[SyntheticSample] = []

    for _ in range(n):
        income = float(rng.uniform(18000, 300000))
        expenses = float(max(5000, income * rng.uniform(0.35, 1.2)))
        debt = float(rng.uniform(0, income * rng.uniform(0.2, 18)))
        savings = float(rng.uniform(0, income * rng.uniform(0.1, 14)))
        emergency = float(rng.uniform(0, 12))
        tx_count = int(rng.integers(12, 220))

        tx_inflow = float(income * rng.uniform(0.8, 1.35))
        tx_outflow = float(expenses * rng.uniform(0.8, 1.3))

        fixed_obligation_ratio = float(rng.uniform(0.15, 0.85))
        discretionary_ratio = float(rng.uniform(0.1, 0.6))
        income_stability = float(rng.uniform(0.03, 0.5))
        net_cashflow_trend = float(rng.uniform(-1.0, 1.0))

        noise = int(rng.normal(0, 4.0))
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
                )
                + noise,
            ),
        )
        risk = _risk_from_score(score)

        samples.append(
            SyntheticSample(
                income=income,
                expenses=expenses,
                debt=debt,
                savings=savings,
                emergency_fund_months=emergency,
                tx_inflow=tx_inflow,
                tx_outflow=tx_outflow,
                tx_count=tx_count,
                fixed_obligation_ratio=fixed_obligation_ratio,
                discretionary_ratio=discretionary_ratio,
                income_stability=income_stability,
                net_cashflow_trend=net_cashflow_trend,
                score=score,
                risk_level=risk,
            )
        )

    return samples


def _load_dataset_samples(path: Path) -> list[SyntheticSample]:
    if not path.exists():
        return []

    samples: list[SyntheticSample] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            samples.append(
                SyntheticSample(
                    income=float(row["income"]),
                    expenses=float(row["expenses"]),
                    debt=float(row["debt"]),
                    savings=float(row["savings"]),
                    emergency_fund_months=float(row["emergency_fund_months"]),
                    tx_inflow=float(row["tx_inflow"]),
                    tx_outflow=float(row["tx_outflow"]),
                    tx_count=int(float(row["tx_count"])),
                    fixed_obligation_ratio=float(row["fixed_obligation_ratio"]),
                    discretionary_ratio=float(row["discretionary_ratio"]),
                    income_stability=float(row["income_stability"]),
                    net_cashflow_trend=float(row["net_cashflow_trend"]),
                    score=int(float(row["score"])),
                    risk_level=str(row["risk_level"]),
                )
            )
    return samples


def _find_real_world_dataset() -> Path | None:
    for path in REAL_WORLD_CANDIDATES:
        if path.exists():
            return path
    return None


def _normalize_credit_card_columns(df: pd.DataFrame) -> pd.DataFrame:
    columns = {col: str(col).strip().upper() for col in df.columns}
    normalized = df.rename(columns=columns)
    if "default payment next month".upper() in normalized.columns:
        normalized = normalized.rename(columns={"DEFAULT PAYMENT NEXT MONTH": "DEFAULT_PAYMENT_NEXT_MONTH"})
    if "default.payment.next.month".upper() in normalized.columns:
        normalized = normalized.rename(columns={"DEFAULT.PAYMENT.NEXT.MONTH": "DEFAULT_PAYMENT_NEXT_MONTH"})
    return normalized


def _load_real_world_samples(path: Path) -> list[SyntheticSample]:
    if path.suffix.lower() in {".xls", ".xlsx"}:
        df = pd.read_excel(path)
        if "LIMIT_BAL" not in {str(col).strip().upper() for col in df.columns}:
            df = pd.read_excel(path, header=1)
    else:
        df = pd.read_csv(path)

    df = _normalize_credit_card_columns(df)
    required = {
        "LIMIT_BAL",
        "AGE",
        "BILL_AMT1",
        "BILL_AMT2",
        "BILL_AMT3",
        "PAY_AMT1",
        "PAY_AMT2",
        "PAY_AMT3",
        "PAY_0",
        "PAY_2",
        "PAY_3",
        "DEFAULT_PAYMENT_NEXT_MONTH",
    }
    if not required.issubset(set(df.columns)):
        return []

    rows: list[SyntheticSample] = []
    for _, row in df.iterrows():
        income = float(max(row["LIMIT_BAL"] * 0.18, 18000))
        expenses = float(max((row["BILL_AMT1"] + row["BILL_AMT2"] + row["BILL_AMT3"]) / 3, 4000))
        debt = float(max(row["BILL_AMT1"], 0))
        savings = float(max(income * 2 - debt, 0))
        emergency = float(max(0.0, min(12.0, savings / max(expenses, 1.0))))
        tx_inflow = float(income)
        tx_outflow = float(expenses)
        tx_count = int(18 + abs(int(row["PAY_0"])) + abs(int(row["PAY_2"])) + abs(int(row["PAY_3"])))

        fixed_obligation_ratio = float(max(0.05, min(0.9, debt / max(income * 12, 1.0) + 0.12)))
        discretionary_ratio = float(max(0.08, min(0.62, expenses / max(income, 1.0) - 0.2)))
        income_stability = float(max(0.03, min(0.45, abs(float(row["AGE"]) - 35) / 120)))
        repayment_stress = (max(int(row["PAY_0"]), 0) + max(int(row["PAY_2"]), 0) + max(int(row["PAY_3"]), 0)) / 12
        net_cashflow_trend = float(max(-1.0, min(1.0, (row["PAY_AMT1"] + row["PAY_AMT2"] + row["PAY_AMT3"]) / max(debt, 1.0) - 0.5 - repayment_stress)))

        score = _score_formula(
            income,
            expenses,
            debt,
            savings,
            emergency,
            fixed_obligation_ratio,
            discretionary_ratio,
            income_stability,
            net_cashflow_trend,
        )
        if int(row["DEFAULT_PAYMENT_NEXT_MONTH"]) == 1:
            score = max(0, score - 20)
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


def _feature_vector(summary: dict) -> list[float]:
    income = float(summary.get("income", 0))
    expenses = float(summary.get("expenses", 0))
    debt = float(summary.get("debt", 0))
    savings = float(summary.get("savings", 0))
    emergency = float(summary.get("emergency_fund_months", 0))
    tx = summary.get("transaction_overview", {})
    adv = summary.get("advanced_features", {})

    tx_inflow = float(tx.get("inflow", 0))
    tx_outflow = float(tx.get("outflow", 0))
    tx_count = float(tx.get("count", 0))

    savings_rate = (income - expenses) / income if income > 0 else 0.0
    expense_ratio = expenses / income if income > 0 else 1.0
    debt_to_income = debt / max(income * 12, 1)

    fixed_obligation_ratio = float(adv.get("fixed_obligation_ratio", 0.0))
    discretionary_ratio = float(adv.get("discretionary_ratio", 0.0))
    income_stability = float(adv.get("income_stability", 0.15))
    net_cashflow_trend = float(adv.get("net_cashflow_trend", 0.0))

    return [
        income,
        expenses,
        debt,
        savings,
        emergency,
        tx_inflow,
        tx_outflow,
        tx_count,
        savings_rate,
        expense_ratio,
        debt_to_income,
        fixed_obligation_ratio,
        discretionary_ratio,
        income_stability,
        net_cashflow_trend,
    ]


def _feature_names() -> list[str]:
    return [
        "income",
        "expenses",
        "debt",
        "savings",
        "emergency_fund_months",
        "tx_inflow",
        "tx_outflow",
        "tx_count",
        "savings_rate",
        "expense_ratio",
        "debt_to_income",
        "fixed_obligation_ratio",
        "discretionary_ratio",
        "income_stability",
        "net_cashflow_trend",
    ]


def train_models(demo_mode: bool = False) -> dict:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    synthetic_samples = _load_dataset_samples(SYNTHETIC_DATASET_PATH) or _sample_training_data()
    real_world_path = _find_real_world_dataset()
    real_world_samples = _load_real_world_samples(real_world_path) if real_world_path else []
    samples = synthetic_samples + real_world_samples

    if demo_mode and len(samples) > 1000:
        import random
        random.seed(42)
        samples = random.sample(samples, 1000)

    x = np.array([
        _feature_vector(
            {
                "income": s.income,
                "expenses": s.expenses,
                "debt": s.debt,
                "savings": s.savings,
                "emergency_fund_months": s.emergency_fund_months,
                "transaction_overview": {
                    "inflow": s.tx_inflow,
                    "outflow": s.tx_outflow,
                    "count": s.tx_count,
                },
                "advanced_features": {
                    "fixed_obligation_ratio": s.fixed_obligation_ratio,
                    "discretionary_ratio": s.discretionary_ratio,
                    "income_stability": s.income_stability,
                    "net_cashflow_trend": s.net_cashflow_trend,
                },
            }
        )
        for s in samples
    ])
    y_risk = np.array([0 if s.risk_level == "low" else 1 if s.risk_level == "medium" else 2 for s in samples])
    y_score = np.array([s.score for s in samples])

    x_train, x_test, y_risk_train, y_risk_test, y_score_train, y_score_test = train_test_split(
        x,
        y_risk,
        y_score,
        test_size=0.2,
        random_state=42,
    )

    clf = RandomForestClassifier(n_estimators=260, max_depth=12, random_state=42)
    reg = RandomForestRegressor(n_estimators=260, max_depth=12, random_state=42)

    clf.fit(x_train, y_risk_train)
    reg.fit(x_train, y_score_train)

    risk_pred = clf.predict(x_test)
    score_pred = reg.predict(x_test)

    metrics = {
        "risk_accuracy": round(float(accuracy_score(y_risk_test, risk_pred)), 4),
        "risk_f1_macro": round(float(f1_score(y_risk_test, risk_pred, average="macro")), 4),
        "score_mae": round(float(mean_absolute_error(y_score_test, score_pred)), 4),
    }

    joblib.dump(clf, CLASSIFIER_PATH)
    joblib.dump(reg, REGRESSOR_PATH)

    meta = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "samples": len(samples),
        "synthetic_samples": len(synthetic_samples),
        "real_world_samples": len(real_world_samples),
        "metrics": metrics,
        "feature_names": _feature_names(),
        "dataset_path": str(SYNTHETIC_DATASET_PATH) if SYNTHETIC_DATASET_PATH.exists() else None,
        "real_world_dataset_path": str(real_world_path) if real_world_path else None,
        "real_world_dataset_name": "UCI Default of Credit Card Clients" if real_world_path else None,
    }
    META_PATH.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def metadata() -> dict | None:
    if not META_PATH.exists():
        return None
    return json.loads(META_PATH.read_text(encoding="utf-8"))


def predict(summary: dict) -> dict:
    if not CLASSIFIER_PATH.exists() or not REGRESSOR_PATH.exists():
        raise RuntimeError("Models not trained. Call POST /api/ml/train first.")

    clf: RandomForestClassifier = joblib.load(CLASSIFIER_PATH)
    reg: RandomForestRegressor = joblib.load(REGRESSOR_PATH)

    vec = np.array([_feature_vector(summary)])
    score = int(round(float(reg.predict(vec)[0])))
    score = max(0, min(100, score))

    risk_idx = int(clf.predict(vec)[0])
    risk = {0: "low", 1: "medium", 2: "high"}.get(risk_idx, _risk_from_score(score))

    proba = clf.predict_proba(vec)[0]
    conf = float(np.max(proba)) if len(proba) else 0.6

    features = {name: value for name, value in zip(_feature_names(), vec[0].tolist(), strict=False)}
    return {
        "score": score,
        "risk_level": risk,
        "confidence": round(conf, 4),
        "feature_vector": features,
    }
