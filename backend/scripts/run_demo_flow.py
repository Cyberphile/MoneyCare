from __future__ import annotations

import io
import json
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

os.environ.setdefault("DATABASE_PATH", str(Path(__file__).resolve().parents[1] / "demo_run.db"))
sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.database import init_db  # noqa: E402
from app.main import app  # noqa: E402


def main() -> None:
    init_db()
    client = TestClient(app)
    token = client.post("/api/auth/demo").json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    profile = {
        "monthly_income": 90000,
        "monthly_expenses": 54000,
        "total_debt": 210000,
        "total_savings": 175000,
        "emergency_fund_months": 2.5,
        "goals": [{"title": "Emergency fund", "target_amount": 300000}],
    }
    r1 = client.post("/api/profile", json=profile, headers=headers)

    csv_content = (
        "date,description,amount,category\n"
        "2026-03-01,Salary,90000,salary\n"
        "2026-03-02,Rent,-22000,rent\n"
        "2026-03-03,Groceries,-4000,groceries\n"
        "2026-03-04,Fuel,-1800,fuel\n"
        "2026-03-05,EMI,-9000,loan\n"
    )
    files = {"file": ("demo.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    r2 = client.post("/api/transactions/upload", files=files, headers=headers)

    r3 = client.post("/api/ml/train", headers=headers)
    r4 = client.post("/api/checkup/run", headers=headers)
    r5 = client.get("/api/checkup/latest", headers=headers)
    r6 = client.get("/api/checkup/history", headers=headers)
    r7 = client.get("/api/ml/metrics", headers=headers)
    r8 = client.get("/api/dashboard/analytics", headers=headers)

    output = {
        "profile_status": r1.status_code,
        "upload": r2.json(),
        "ml_train": r3.json(),
        "checkup": r4.json(),
        "latest": r5.json(),
        "history_count": len(r6.json().get("reports", [])),
        "metrics": r7.json(),
        "analytics": r8.json(),
    }

    out_path = Path(__file__).resolve().parents[2] / "artifacts" / "demo_output.json"
    out_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(f"Wrote demo output to {out_path}")


if __name__ == "__main__":
    main()
