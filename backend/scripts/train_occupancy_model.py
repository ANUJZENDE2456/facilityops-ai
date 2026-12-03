import json
from pathlib import Path

import joblib
import pandas as pd

from sqlalchemy import select

from app.database.session import SessionLocal
from app.models import Space, OccupancyReading

from app.ml.occupancy_forecast import (
    FEATURES,
    train_model,
)


MODEL_DIR = (
    Path(__file__).resolve().parent.parent
    / "artifacts"
    / "occupancy"
)


def main():

    print("Loading occupancy dataset...")

    with SessionLocal() as db:

        statement = (
            select(
                OccupancyReading.space_id,
                OccupancyReading.recorded_at,
                OccupancyReading.occupancy_count,
                Space.capacity,
            )
            .join(
                Space,
                Space.id == OccupancyReading.space_id,
            )
            .order_by(
                OccupancyReading.space_id,
                OccupancyReading.recorded_at,
            )
        )

        rows = db.execute(statement).all()

    df = pd.DataFrame(
        rows,
        columns=[
            "space_id",
            "recorded_at",
            "occupancy_count",
            "capacity",
        ],
    )

    if df.empty:
        raise ValueError(
            "No occupancy readings available."
        )

    print(f"Total readings: {len(df)}")
    print(f"Total spaces: {df['space_id'].nunique()}")

    print("Training Random Forest model...")

    model, metrics = train_model(df)

    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    joblib.dump(
        {
            "model": model,
            "features": FEATURES,
            "metrics": metrics,
        },
        MODEL_DIR / "occupancy_forecast.joblib",
    )

    with (MODEL_DIR / "metrics.json").open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(metrics, file, indent=4)

    print("\n========== MODEL EVALUATION ==========")

    for key, value in metrics.items():
        print(f"{key}: {value}")

    print("\nModel saved successfully.")
    print(f"Location: {MODEL_DIR}")


if __name__ == "__main__":
    main()