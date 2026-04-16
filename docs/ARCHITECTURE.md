# Money Care Architecture

## High-Level Components

```mermaid
flowchart LR
  U[User] --> FE[React Frontend]
  FE --> API[FastAPI Backend]
  API --> DB[(SQLite/PostgreSQL)]
  API --> LLM[LLM Service]
  API --> ML[ML Pipeline\nRandomForest Classifier+Regressor]
  ML --> MODELS[(Model Artifacts .joblib)]
  API --> REPORTS[(Health Reports + ML Insights)]
```

## Data Flow

1. User submits profile and goals from frontend.
2. User uploads transaction CSV.
3. Backend normalizes and stores transaction records.
4. ML model (if trained) predicts risk + score prior.
5. LLM generates structured advisory report.
6. Backend validates output schema; uses deterministic fallback if needed.
7. Final report + ML insights are persisted and shown on dashboard/history.

## ML Lifecycle

1. `POST /api/ml/train` generates synthetic training data and trains two models.
2. Metrics (`accuracy`, `f1_macro`, `mae`) are stored in metadata JSON.
3. Models are saved in `backend/app/ml_models/`.
4. `POST /api/ml/predict` returns score/risk/confidence and feature vector.

## Reliability and Safety

- LLM output validated against strict Pydantic schema.
- Fallback checkup report used on invalid JSON/error.
- Warning banner included: AI-generated, not financial advice.
- Sensitive keys read from environment (`.env`), not hardcoded.
