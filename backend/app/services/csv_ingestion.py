from __future__ import annotations

import hashlib
import io
from datetime import datetime

CATEGORY_MAP = {
    "food": "food",
    "groceries": "food",
    "restaurant": "food",
    "rent": "housing",
    "mortgage": "housing",
    "electricity": "utilities",
    "water": "utilities",
    "internet": "utilities",
    "fuel": "transport",
    "transport": "transport",
    "uber": "transport",
    "salary": "income",
    "bonus": "income",
    "emi": "debt_payment",
    "loan": "debt_payment",
    "insurance": "insurance",
    "medical": "healthcare",
    "doctor": "healthcare",
    "shopping": "lifestyle",
    "entertainment": "lifestyle",
    "movie": "entertainment",
    "netflix": "entertainment",
    "sip": "investments",
    "mutual fund": "investments",
    "stocks": "investments",
    "bill": "bills",
    "mobile bill": "bills",
    "gas": "bills",
    "travel": "travel",
    "flight": "travel",
    "train": "travel",
}


def normalize_category(raw: str) -> tuple[str, bool]:
    key = (raw or "").strip().lower()
    if key in CATEGORY_MAP:
        return CATEGORY_MAP[key], False
    return "other", True


def normalize_date(raw: str) -> str:
    raw = raw.strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            continue
    raise ValueError(f"Unsupported date format: {raw}")


def tx_fingerprint(tx_date: str, description: str, amount: float) -> str:
    canonical = f"{tx_date}|{description.strip().lower()}|{amount:.2f}"
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def decode_upload(content: bytes) -> io.StringIO:
    try:
        return io.StringIO(content.decode("utf-8"))
    except UnicodeDecodeError:
        return io.StringIO(content.decode("latin-1"))
