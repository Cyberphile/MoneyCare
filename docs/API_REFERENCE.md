# Money Care API Reference

## Core Endpoints

### POST `/api/profile`
Create/update financial profile.

### POST `/api/transactions/upload`
Upload CSV with headers: `date,description,amount,category`.

### POST `/api/checkup/run`
Runs AI + ML-enhanced financial health checkup.

### GET `/api/checkup/latest`
Returns latest report.

### GET `/api/checkup/history`
Returns up to 20 latest reports.

## ML Endpoints

### POST `/api/ml/train`
Trains RandomForest classifier/regressor and persists artifacts.

### GET `/api/ml/metrics`
Returns model availability + training metadata and metrics.

### POST `/api/ml/predict`
Predicts current profile score/risk/confidence using trained model.

## Sample Checkup Response Shape

```json
{
  "report": {
    "score": 73,
    "risk_level": "medium",
    "key_issues": ["..."],
    "recommendations": [
      {
        "title": "...",
        "priority": "high",
        "impact": "...",
        "action_steps": ["..."]
      }
    ],
    "monthly_snapshot": {
      "income": 85000,
      "expenses": 52000,
      "debt": 180000,
      "savings": 210000,
      "savings_rate": 0.388
    }
  },
  "confidence": 0.82,
  "warning_banner": "AI-generated insights. This is not financial advice.",
  "ml_insights": {
    "score": 70,
    "risk_level": "medium",
    "confidence": 0.86,
    "feature_vector": {}
  }
}
```
