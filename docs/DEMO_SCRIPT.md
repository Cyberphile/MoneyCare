# Demo Walkthrough Script (2-4 Minutes)

## 1. Problem Statement
"Money Care provides an AI + ML based financial health checkup that converts raw personal finance data into actionable insights."

## 2. Input Flow
1. Open app.
2. Fill onboarding profile (income, expenses, debt, savings).
3. Upload transaction CSV.

## 3. ML Demonstration
1. Click **Train ML Models**.
2. Show model metrics: risk accuracy, macro F1, score MAE.
3. Explain model outputs: predicted score, risk level, confidence.

## 4. AI Checkup
1. Click **Run Checkup**.
2. Show final health score, risk level, key issues.
3. Show recommendations with priorities and action steps.
4. Mention warning banner (not financial advice).

## 5. Tracking
1. Run checkup again after changing profile values.
2. Show history chart updates and trend progression.

## 6. Technical Summary
- FastAPI backend + React frontend.
- Structured LLM output + fallback logic.
- Trainable ML pipeline (classification + regression).
- Persisted reports and model metadata.
