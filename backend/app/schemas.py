from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator


RiskLevel = Literal["low", "medium", "high"]
Priority = Literal["high", "medium", "low"]


class GoalInput(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    target_amount: float | None = Field(default=None, ge=0)
    target_date: date | None = None


class ProfileInput(BaseModel):
    monthly_income: float = Field(gt=0)
    monthly_expenses: float = Field(ge=0)
    total_debt: float = Field(ge=0)
    total_savings: float = Field(ge=0)
    emergency_fund_months: float = Field(default=0, ge=0)
    age: int | None = Field(default=None, ge=18, le=100)
    tax_saving_preference: bool = False
    goals: list[GoalInput] = Field(default_factory=list)

    @field_validator("monthly_expenses")
    @classmethod
    def expenses_not_extreme(cls, value: float) -> float:
        if value > 1_000_000:
            raise ValueError("monthly_expenses is unrealistic for MVP data")
        return value


class RegisterInput(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str
    password: str = Field(min_length=6)


class LoginInput(BaseModel):
    email: str
    password: str


class AuthResponse(BaseModel):
    user: dict | None = None
    access_token: str
    token_type: str
    expires_at: str


class Recommendation(BaseModel):
    title: str
    priority: Priority
    impact: str
    action_steps: list[str] = Field(default_factory=list)


class MonthlySnapshot(BaseModel):
    income: float
    expenses: float
    debt: float
    savings: float
    savings_rate: float


class FinancialHealthReport(BaseModel):
    score: int = Field(ge=0, le=100)
    risk_level: RiskLevel
    key_issues: list[str]
    recommendations: list[Recommendation]
    monthly_snapshot: MonthlySnapshot


class RunCheckupResponse(BaseModel):
    report: FinancialHealthReport
    confidence: float = Field(ge=0, le=1)
    warning_banner: str
    ml_insights: dict | None = None
    rule_based_score: int = Field(ge=0, le=100)
    score_breakdown: dict
    explainability: dict
    goal_projection: list[dict]
    goal_based_recommendations: list[dict] = Field(default_factory=list)


class TransactionUploadResponse(BaseModel):
    inserted: int
    duplicates_skipped: int
    unknown_categories: int


class HistoryItem(BaseModel):
    id: int
    created_at: str
    report: FinancialHealthReport
    confidence: float
    warning_banner: str
    ml_insights: dict | None = None
    rule_based_score: int | None = None
    score_breakdown: dict | None = None
    explainability: dict | None = None
    goal_projection: list[dict] = Field(default_factory=list)
    goal_based_recommendations: list[dict] = Field(default_factory=list)


class HistoryResponse(BaseModel):
    reports: list[HistoryItem]


class LatestResponse(BaseModel):
    latest: HistoryItem | None


class MLTrainingResponse(BaseModel):
    trained_at: str
    samples: int
    metrics: dict


class MLPredictionResponse(BaseModel):
    score: int = Field(ge=0, le=100)
    risk_level: RiskLevel
    confidence: float = Field(ge=0, le=1)
    feature_vector: dict


class MLMetricsResponse(BaseModel):
    available: bool
    metadata: dict | None = None


class DashboardAnalyticsResponse(BaseModel):
    spending_distribution: list[dict]
    category_wise_spending: list[dict]
    savings_vs_expenses_trend: list[dict]
    score_trend: list[dict]
    category_monthly_table: list[dict] = Field(default_factory=list)


class ChatAskInput(BaseModel):
    message: str = Field(min_length=2, max_length=1200)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    message: str
    created_at: str


class ChatAskResponse(BaseModel):
    reply: str
    warning_banner: str
    mode: Literal["llm", "fallback"]
    llm_available: bool
    llm_configured: bool
    llm_error: str | None = None


class ChatStatusResponse(BaseModel):
    mode: Literal["llm", "fallback"]
    llm_available: bool
    response_mode: Literal["llm", "fallback"] | None = None


class ChatHistoryResponse(BaseModel):
    messages: list[ChatMessage]
