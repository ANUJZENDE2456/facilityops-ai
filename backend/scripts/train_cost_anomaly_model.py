import json
from pathlib import Path

import joblib
import pandas as pd

from sqlalchemy import select

from app.database import SessionLocal
from app.models import OperationalExpense

from app.ml.cost_anomaly import (
    FEATURES,
    train_model,
)


ARTIFACT_DIR = (
    Path(__file__).resolve().parents[1]
    / "artifacts"
    / "cost"
)


def load_expense_data():
    with SessionLocal() as db:
        rows = db.execute(
            select(
                OperationalExpense.id.label(
                    "expense_id"
                ),
                OperationalExpense.facility_id,
                OperationalExpense.category,
                OperationalExpense.subcategory,
                OperationalExpense.amount,
                OperationalExpense.expense_date,
                OperationalExpense.source,
            )
            .where(
                OperationalExpense.currency == "INR",
                OperationalExpense.amount >= 0,
            )
            .order_by(
                OperationalExpense.expense_date,
                OperationalExpense.id,
            )
        ).mappings().all()

        return pd.DataFrame(
            [dict(row) for row in rows]
        )


def main():
    print(
        "\n========== COST ANOMALY MODEL TRAINING =========="
    )

    df = load_expense_data()

    if df.empty:
        raise RuntimeError(
            "No operational expense data found."
        )

    print(f"Total records: {len(df):,}")

    print(
        f"Facilities: "
        f"{df['facility_id'].nunique()}"
    )

    print(
        f"Categories: "
        f"{df['category'].nunique()}"
    )

    print(
        f"Injected anomalies: "
        f"{(df['subcategory'] == 'UNPLANNED_EXPENSE').sum()}"
    )

    model, baselines, metrics = train_model(df)

    ARTIFACT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    model_path = (
        ARTIFACT_DIR
        / "cost_anomaly.joblib"
    )

    metrics_path = (
        ARTIFACT_DIR
        / "anomaly_metrics.json"
    )

    joblib.dump(
        {
            "model": model,
            "baselines": baselines,
            "features": FEATURES,
            "metrics": metrics,
        },
        model_path,
    )

    metrics_path.write_text(
        json.dumps(metrics, indent=2),
        encoding="utf-8",
    )

    print("\n========== MODEL METRICS ==========")

    print(
        json.dumps(
            metrics,
            indent=2,
        )
    )

    print(f"\nModel saved: {model_path}")

    print(
        f"Model size: "
        f"{model_path.stat().st_size / 1024:.2f} KB"
    )

    print("\nCost Anomaly Model Training: SUCCESS")


if __name__ == "__main__":
    main()