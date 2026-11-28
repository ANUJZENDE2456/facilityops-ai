from pathlib import Path

import joblib
import pandas as pd

from sqlalchemy import select

from app.database.session import SessionLocal
from app.models import Space, OccupancyReading
from app.ml.occupancy_forecast import (
    forecast_next_24_hours,
)


MODEL_PATH = (
    Path(__file__).resolve().parent.parent
    / "artifacts"
    / "occupancy"
    / "occupancy_forecast.joblib"
)


def main():

    artifact = joblib.load(MODEL_PATH)
    model = artifact["model"]

    with SessionLocal() as db:

        rows = db.execute(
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
        ).all()

    df = pd.DataFrame(
        rows,
        columns=[
            "space_id",
            "recorded_at",
            "occupancy_count",
            "capacity",
        ],
    )

    forecasts = forecast_next_24_hours(
        model, df
    )

    print("\n========== OCCUPANCY FORECAST ==========")

    print(f"Total forecasts: {len(forecasts)}")

    print(
        f"Spaces forecasted: "
        f"{len(set(r['space_id'] for r in forecasts))}"
    )

    for forecast in forecasts[:10]:
        print(forecast)

    print("\nForecast generation completed.")


if __name__ == "__main__":
    main()