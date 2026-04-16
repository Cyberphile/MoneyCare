from __future__ import annotations

import csv
import json
from collections import defaultdict
from statistics import pstdev

from fastapi import APIRouter, File, Header, HTTPException, UploadFile

from app.database import get_connection, parse_json_field
from app.schemas import (
    AuthResponse,
    ChatAskInput,
    ChatAskResponse,
    ChatHistoryResponse,
    ChatMessage,
    ChatStatusResponse,
    DashboardAnalyticsResponse,
    HistoryItem,
    HistoryResponse,
    LatestResponse,
    LoginInput,
    MLMetricsResponse,
    MLPredictionResponse,
    MLTrainingResponse,
    ProfileInput,
    RegisterInput,
    RunCheckupResponse,
    TransactionUploadResponse,
)
from app.services.analytics import analytics_payload
from app.services.auth import create_demo_token, login_user, register_user, require_user_id_from_token
from app.services.chat_assistant import ask_financial_assistant, build_chat_context, chat_mode_status
from app.services.checkup import generate_report
from app.services.csv_ingestion import (
    decode_upload,
    normalize_category,
    normalize_date,
    tx_fingerprint,
)
from app.services.ml_pipeline import metadata as ml_metadata
from app.services.ml_pipeline import predict as ml_predict
from app.services.ml_pipeline import train_models

router = APIRouter(prefix="/api")


def _user_id_from_auth(authorization: str | None) -> int:
    return require_user_id_from_token(authorization)


def _compute_advanced_features(income: float, transactions: list[dict]) -> dict:
    fixed_cats = {"housing", "utilities", "debt_payment", "insurance", "bills"}
    discretionary_cats = {"lifestyle", "entertainment", "travel", "shopping", "food"}

    total_spend = 0.0
    fixed_spend = 0.0
    discretionary_spend = 0.0
    by_month = defaultdict(lambda: {"inflow": 0.0, "outflow": 0.0})

    for tx in transactions:
        amount = float(tx["amount"])
        cat = tx.get("category", "other")
        month = tx["tx_date"][:7]

        if amount >= 0:
            by_month[month]["inflow"] += amount
        else:
            value = abs(amount)
            by_month[month]["outflow"] += value
            total_spend += value
            if cat in fixed_cats:
                fixed_spend += value
            if cat in discretionary_cats:
                discretionary_spend += value

    monthly_inflows = [v["inflow"] for _, v in sorted(by_month.items())]
    monthly_nets = [v["inflow"] - v["outflow"] for _, v in sorted(by_month.items())]

    if len(monthly_inflows) >= 2:
        inflow_mean = sum(monthly_inflows) / len(monthly_inflows)
        income_stability = pstdev(monthly_inflows) / max(inflow_mean, 1.0)
    else:
        income_stability = 0.15

    if len(monthly_nets) >= 2:
        n = len(monthly_nets)
        x_mean = (n - 1) / 2
        y_mean = sum(monthly_nets) / n
        denom = sum((i - x_mean) ** 2 for i in range(n)) or 1.0
        slope = sum((i - x_mean) * (monthly_nets[i] - y_mean) for i in range(n)) / denom
        trend_norm = max(-1.0, min(1.0, slope / max(abs(y_mean), 1.0)))
    else:
        trend_norm = 0.0

    return {
        "fixed_obligation_ratio": fixed_spend / max(income, 1.0),
        "discretionary_ratio": discretionary_spend / max(total_spend, 1.0),
        "income_stability": income_stability,
        "net_cashflow_trend": trend_norm,
    }


def _load_summary_or_400(user_id: int) -> dict:
    conn = get_connection()
    try:
        profile = conn.execute(
            "SELECT * FROM financial_profiles WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if not profile:
            raise HTTPException(status_code=400, detail="Profile not found. Submit /api/profile first.")

        tx_stats = conn.execute(
            """
            SELECT
                COALESCE(SUM(CASE WHEN amount > 0 THEN amount ELSE 0 END), 0) AS inflow,
                COALESCE(SUM(CASE WHEN amount < 0 THEN ABS(amount) ELSE 0 END), 0) AS outflow,
                COUNT(*) AS tx_count
            FROM transactions
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()

        tx_rows = conn.execute(
            """
            SELECT tx_date, amount, category
            FROM transactions
            WHERE user_id = ?
            ORDER BY tx_date ASC
            """,
            (user_id,),
        ).fetchall()
    finally:
        conn.close()

    income = float(profile["monthly_income"])
    transactions = [dict(r) for r in tx_rows]
    advanced_features = _compute_advanced_features(income, transactions)

    return {
        "income": income,
        "expenses": float(profile["monthly_expenses"]),
        "debt": float(profile["total_debt"]),
        "savings": float(profile["total_savings"]),
        "emergency_fund_months": float(profile["emergency_fund_months"]),
        "age": int(profile["age"]) if profile["age"] is not None else None,
        "tax_saving_preference": bool(profile["tax_saving_preference"]),
        "goals": parse_json_field(profile["goals_json"], []),
        "transaction_overview": {
            "inflow": float(tx_stats["inflow"]),
            "outflow": float(tx_stats["outflow"]),
            "count": int(tx_stats["tx_count"]),
        },
        "advanced_features": advanced_features,
    }


def _load_transactions(user_id: int) -> list[dict]:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT tx_date, description, amount, category FROM transactions WHERE user_id = ? ORDER BY tx_date ASC",
            (user_id,),
        ).fetchall()
    finally:
        conn.close()
    return [dict(row) for row in rows]


def _load_latest_report(user_id: int) -> dict | None:
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT report_json, detail_json
            FROM health_reports
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id,),
        ).fetchone()
    finally:
        conn.close()
    if not row:
        return None
    report = json.loads(row["report_json"])
    details = json.loads(row["detail_json"]) if row["detail_json"] else {}
    return {**details, "report": report}


def _load_recent_chat(user_id: int, limit: int = 12) -> list[dict]:
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT role, message, created_at
            FROM chat_messages
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in reversed(rows)]


def _load_score_history(user_id: int, limit: int = 8) -> list[dict]:
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT created_at, report_json
            FROM health_reports
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    finally:
        conn.close()

    history = []
    for row in reversed(rows):
        report = json.loads(row["report_json"])
        history.append(
            {
                "created_at": row["created_at"],
                "score": report.get("score"),
                "risk_level": report.get("risk_level"),
            }
        )
    return history


def _save_chat_message(user_id: int, role: str, message: str) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO chat_messages (user_id, role, message) VALUES (?, ?, ?)",
            (user_id, role, message),
        )
        conn.commit()
    finally:
        conn.close()


@router.post("/auth/register", response_model=AuthResponse)
def register(payload: RegisterInput) -> AuthResponse:
    user = register_user(payload.name, payload.email, payload.password)
    token = create_demo_token() if user["id"] == 1 else login_user(payload.email, payload.password)
    if "user" in token:
        return AuthResponse(**token)
    return AuthResponse(user=user, **token)


@router.post("/auth/login", response_model=AuthResponse)
def login(payload: LoginInput) -> AuthResponse:
    return AuthResponse(**login_user(payload.email, payload.password))


@router.post("/auth/demo", response_model=AuthResponse)
def demo_auth() -> AuthResponse:
    token = create_demo_token()
    return AuthResponse(
        user={"id": 1, "name": "Demo User", "email": "demo@moneycare.local"},
        **token,
    )


@router.post("/profile")
def create_or_update_profile(payload: ProfileInput, authorization: str | None = Header(default=None)) -> dict:
    user_id = _user_id_from_auth(authorization)
    conn = get_connection()
    try:
        goals_json = json.dumps([goal.model_dump(mode="json") for goal in payload.goals])
        conn.execute(
            """
            INSERT INTO financial_profiles (
                user_id, monthly_income, monthly_expenses, total_debt, total_savings,
                emergency_fund_months, age, tax_saving_preference, goals_json, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                monthly_income = excluded.monthly_income,
                monthly_expenses = excluded.monthly_expenses,
                total_debt = excluded.total_debt,
                total_savings = excluded.total_savings,
                emergency_fund_months = excluded.emergency_fund_months,
                age = excluded.age,
                tax_saving_preference = excluded.tax_saving_preference,
                goals_json = excluded.goals_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                user_id,
                payload.monthly_income,
                payload.monthly_expenses,
                payload.total_debt,
                payload.total_savings,
                payload.emergency_fund_months,
                payload.age,
                int(payload.tax_saving_preference),
                goals_json,
            ),
        )
        conn.execute("DELETE FROM goals WHERE user_id = ?", (user_id,))
        for goal in payload.goals:
            conn.execute(
                """
                INSERT INTO goals (user_id, title, target_amount, target_date, status)
                VALUES (?, ?, ?, ?, 'active')
                """,
                (
                    user_id,
                    goal.title,
                    goal.target_amount,
                    goal.target_date.isoformat() if goal.target_date else None,
                ),
            )
        conn.commit()
    finally:
        conn.close()

    return {"status": "ok"}


@router.post("/transactions/upload", response_model=TransactionUploadResponse)
async def upload_transactions(
    file: UploadFile = File(...),
    authorization: str | None = Header(default=None),
) -> TransactionUploadResponse:
    user_id = _user_id_from_auth(authorization)

    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    content = await file.read()
    stream = decode_upload(content)
    reader = csv.DictReader(stream)

    def _norm_header(value: str) -> str:
        return value.strip().lower().lstrip("\ufeff")

    required = {"date", "description", "amount", "category"}
    if not reader.fieldnames:
        raise HTTPException(
            status_code=400,
            detail="CSV must include headers: date, description, amount, category",
        )

    normalized_fieldnames = [_norm_header(x) for x in reader.fieldnames]
    if not required.issubset(set(normalized_fieldnames)):
        raise HTTPException(
            status_code=400,
            detail="CSV must include headers: date, description, amount, category",
        )

    # Remap incoming row keys to normalized keys to tolerate BOM/casing/spacing differences.
    index_map = {name: idx for idx, name in enumerate(normalized_fieldnames)}

    inserted = 0
    duplicates = 0
    unknown_categories = 0

    conn = get_connection()
    try:
        for row in reader:
            try:
                raw_values = list(row.values())
                normalized_row = {
                    key: (raw_values[idx] if idx < len(raw_values) else "")
                    for key, idx in index_map.items()
                }

                tx_date = normalize_date(normalized_row.get("date", ""))
                description = (normalized_row.get("description", "") or "").strip()
                amount = float(normalized_row.get("amount", 0))
                category, unknown = normalize_category(normalized_row.get("category", ""))
                fingerprint = tx_fingerprint(tx_date, description, amount)

                conn.execute(
                    """
                    INSERT INTO transactions (user_id, tx_date, description, amount, category, fingerprint)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (user_id, tx_date, description, amount, category, fingerprint),
                )
                inserted += 1
                unknown_categories += 1 if unknown else 0
            except ValueError:
                continue
            except Exception as ex:
                if "UNIQUE constraint failed" in str(ex):
                    duplicates += 1
                else:
                    raise
        conn.commit()
    finally:
        conn.close()

    return TransactionUploadResponse(
        inserted=inserted,
        duplicates_skipped=duplicates,
        unknown_categories=unknown_categories,
    )


@router.post("/checkup/run", response_model=RunCheckupResponse)
def run_checkup(authorization: str | None = Header(default=None)) -> RunCheckupResponse:
    user_id = _user_id_from_auth(authorization)
    summary = _load_summary_or_400(user_id)
    transactions = _load_transactions(user_id)

    report, confidence, warning_banner, ml_insights, rule_bundle, explain, goals, goal_based = generate_report(summary, transactions)

    conn = get_connection()
    try:
        detail_payload = json.dumps(
            {
                "rule_based_score": int(rule_bundle["rule_based_score"]),
                "score_breakdown": {
                    "weights": rule_bundle["weights"],
                    "weighted_points": rule_bundle["weighted_points"],
                    "factor_scores": rule_bundle["factor_scores"],
                    "derived_metrics": rule_bundle["derived_metrics"],
                },
                "explainability": explain,
                "goal_projection": goals,
                "goal_based_recommendations": goal_based,
            }
        )
        conn.execute(
            """
            INSERT INTO health_reports (user_id, report_json, ml_json, detail_json, confidence, warning_banner)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                report.model_dump_json(),
                json.dumps(ml_insights) if ml_insights else None,
                detail_payload,
                confidence,
                warning_banner,
            ),
        )
        conn.commit()
    finally:
        conn.close()

    return RunCheckupResponse(
        report=report,
        confidence=confidence,
        warning_banner=warning_banner,
        ml_insights=ml_insights,
        rule_based_score=int(rule_bundle["rule_based_score"]),
        score_breakdown={
            "weights": rule_bundle["weights"],
            "weighted_points": rule_bundle["weighted_points"],
            "factor_scores": rule_bundle["factor_scores"],
            "derived_metrics": rule_bundle["derived_metrics"],
        },
        explainability=explain,
        goal_projection=goals,
        goal_based_recommendations=goal_based,
    )


@router.get("/checkup/latest", response_model=LatestResponse)
def latest_checkup(authorization: str | None = Header(default=None)) -> LatestResponse:
    user_id = _user_id_from_auth(authorization)

    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT id, created_at, report_json, ml_json, detail_json, confidence, warning_banner
            FROM health_reports
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id,),
        ).fetchone()
    finally:
        conn.close()

    if not row:
        return LatestResponse(latest=None)

    detail = json.loads(row["detail_json"]) if row["detail_json"] else {}

    return LatestResponse(
        latest=HistoryItem(
            id=row["id"],
            created_at=row["created_at"],
            report=json.loads(row["report_json"]),
            confidence=float(row["confidence"]),
            warning_banner=row["warning_banner"],
            ml_insights=json.loads(row["ml_json"]) if row["ml_json"] else None,
            rule_based_score=detail.get("rule_based_score"),
            score_breakdown=detail.get("score_breakdown"),
            explainability=detail.get("explainability"),
            goal_projection=detail.get("goal_projection") or [],
            goal_based_recommendations=detail.get("goal_based_recommendations") or [],
        )
    )


@router.get("/checkup/history", response_model=HistoryResponse)
def history_checkups(authorization: str | None = Header(default=None)) -> HistoryResponse:
    user_id = _user_id_from_auth(authorization)

    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, created_at, report_json, ml_json, detail_json, confidence, warning_banner
            FROM health_reports
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 20
            """,
            (user_id,),
        ).fetchall()
    finally:
        conn.close()

    reports = [
        HistoryItem(
            id=row["id"],
            created_at=row["created_at"],
            report=json.loads(row["report_json"]),
            confidence=float(row["confidence"]),
            warning_banner=row["warning_banner"],
            ml_insights=json.loads(row["ml_json"]) if row["ml_json"] else None,
            rule_based_score=(json.loads(row["detail_json"]).get("rule_based_score") if row["detail_json"] else None),
            score_breakdown=(json.loads(row["detail_json"]).get("score_breakdown") if row["detail_json"] else None),
            explainability=(json.loads(row["detail_json"]).get("explainability") if row["detail_json"] else None),
            goal_projection=(json.loads(row["detail_json"]).get("goal_projection") if row["detail_json"] else []),
            goal_based_recommendations=(json.loads(row["detail_json"]).get("goal_based_recommendations") if row["detail_json"] else []),
        )
        for row in rows
    ]
    return HistoryResponse(reports=reports)


@router.get("/dashboard/analytics", response_model=DashboardAnalyticsResponse)
def dashboard_analytics(authorization: str | None = Header(default=None)) -> DashboardAnalyticsResponse:
    user_id = _user_id_from_auth(authorization)
    summary = _load_summary_or_400(user_id)
    transactions = _load_transactions(user_id)

    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT created_at, report_json
            FROM health_reports
            WHERE user_id = ?
            ORDER BY id ASC
            """,
            (user_id,),
        ).fetchall()
    finally:
        conn.close()

    reports = [{"created_at": r["created_at"], "report": json.loads(r["report_json"])} for r in rows]
    payload = analytics_payload(transactions, reports, float(summary["income"]))
    return DashboardAnalyticsResponse(**payload)


@router.post("/ml/train", response_model=MLTrainingResponse)
def train_ml_models(demo_mode: bool = False, authorization: str | None = Header(default=None)) -> MLTrainingResponse:
    _user_id_from_auth(authorization)
    meta = train_models(demo_mode=demo_mode)
    return MLTrainingResponse(
        trained_at=meta["trained_at"],
        samples=int(meta["samples"]),
        metrics=meta["metrics"],
    )


@router.get("/ml/metrics", response_model=MLMetricsResponse)
def get_ml_metrics(authorization: str | None = Header(default=None)) -> MLMetricsResponse:
    _user_id_from_auth(authorization)
    meta = ml_metadata()
    return MLMetricsResponse(available=meta is not None, metadata=meta)


@router.post("/ml/predict", response_model=MLPredictionResponse)
def ml_predict_current_profile(authorization: str | None = Header(default=None)) -> MLPredictionResponse:
    user_id = _user_id_from_auth(authorization)
    summary = _load_summary_or_400(user_id)
    prediction = ml_predict(summary)
    return MLPredictionResponse(**prediction)


@router.post("/chat/ask", response_model=ChatAskResponse)
def chat_ask(payload: ChatAskInput, authorization: str | None = Header(default=None)) -> ChatAskResponse:
    user_id = _user_id_from_auth(authorization)
    try:
        summary = _load_summary_or_400(user_id)
    except HTTPException:
        summary = {
            "income": 0,
            "expenses": 0,
            "debt": 0,
            "savings": 0,
            "emergency_fund_months": 0,
            "age": None,
            "tax_saving_preference": False,
            "advanced_features": {},
        }

    latest_report = _load_latest_report(user_id)
    recent_chat = _load_recent_chat(user_id, limit=10)
    score_history = _load_score_history(user_id, limit=8)
    transactions = _load_transactions(user_id)
    context = build_chat_context(summary, latest_report, recent_chat, score_history, transactions)

    _save_chat_message(user_id, "user", payload.message)
    assistant_result = ask_financial_assistant(payload.message, context)
    reply = assistant_result["reply"]
    _save_chat_message(user_id, "assistant", reply)
    mode_state = chat_mode_status()

    return ChatAskResponse(
        reply=reply,
        warning_banner="AI assistant output is educational and not financial advice.",
        mode=assistant_result["mode"],
        llm_available=bool(mode_state["llm_available"]),
        llm_configured=bool(mode_state["llm_available"]),
        llm_error=assistant_result.get("error"),
    )


@router.get("/chat/history", response_model=ChatHistoryResponse)
def chat_history(authorization: str | None = Header(default=None)) -> ChatHistoryResponse:
    user_id = _user_id_from_auth(authorization)
    rows = _load_recent_chat(user_id, limit=24)
    return ChatHistoryResponse(
        messages=[
            ChatMessage(role=row["role"], message=row["message"], created_at=row["created_at"])
            for row in rows
        ]
    )


@router.get("/chat/status", response_model=ChatStatusResponse)
def chat_status(authorization: str | None = Header(default=None)) -> ChatStatusResponse:
    _user_id_from_auth(authorization)
    state = chat_mode_status()
    return ChatStatusResponse(**state)
