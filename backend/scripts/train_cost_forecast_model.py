import json
from pathlib import Path

import joblib

from scripts.train_cost_anomaly_model import (
    load_expense_data,
)

from app.ml.cost_forecast import (
    FEATURES,
    prepare_daily_data,
    train_model,
    forecast_daily,
)

ARTIFACT_DIR = (
    Path(__file__).resolve().parents[1]
    / "artifacts"
    / "cost"
)

def main():
    print(
        "\n========== COST FORECAST MODEL TRAINING =========="
    )

    df = load_expense_data()

    if df.empty:
        raise RuntimeError(
            "No expense data available."
        )

    daily = prepare_daily_data(df)

    print(f"Expense records: {len(df):,}")
    print(f"Daily observations: {len(daily):,}")

    print(
        f"Facilities: "
        f"{daily['facility_id'].nunique()}"
    )

    print(
        f"Start date: "
        f"{daily['expense_date'].min().date()}"
    )

    print(
        f"End date: "
        f"{daily['expense_date'].max().date()}"
    )

    model, metrics = train_model(df)

    ARTIFACT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    model_path = (
        ARTIFACT_DIR
        / "cost_forecast.joblib"
    )

    metrics_path = (
        ARTIFACT_DIR
        / "forecast_metrics.json"
    )

    joblib.dump(
        {
            "model": model,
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
        json.dumps(metrics, indent=2)
    )

    print(
        "\n========== NEXT 30 DAYS FORECAST =========="
    )

    forecasts = forecast_daily(
        model,
        daily,
        days=30,
    )

    print(
        f"Total forecasts: {len(forecasts)}"
    )

    facility_ids = sorted(
        daily["facility_id"].unique()
    )

    for facility_id in facility_ids:
        facility_forecasts = [
            row for row in forecasts
            if row["facility_id"] == facility_id
        ]

        total = sum(
            row["predicted_cost"]
            for row in facility_forecasts
        )

        print(f"\nFacility {facility_id}")

        print(
            f"  Forecast start: "
            f"{facility_forecasts[0]['expense_date']}"
        )

        print(
            f"  Forecast end: "
            f"{facility_forecasts[-1]['expense_date']}"
        )

        print(
            f"  Predicted 30-day expenditure: "
            f"INR {total:,.2f}"
        )

        print(
            f"  Predicted average daily cost: "
            f"INR {total / 30:,.2f}"
        )

    print(f"\nModel saved: {model_path}")

    print(
        f"Model size: "
        f"{model_path.stat().st_size / 1024:.2f} KB"
    )

    print(
        "\nCost Forecast Model Training: SUCCESS"
    )

if __name__ == "__main__":
    main()