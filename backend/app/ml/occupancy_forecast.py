import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)


FEATURES = [
    "space_id",
    "capacity",
    "hour",
    "day_of_week",
    "is_weekend",
    "hour_sin",
    "hour_cos",
    "lag_24",
    "lag_168",
]


def prepare_features(df):
    df = df.copy()

    df["recorded_at"] = pd.to_datetime(
        df["recorded_at"], utc=True
    )

    df = df.sort_values(
        ["space_id", "recorded_at"]
    ).reset_index(drop=True)

    local_time = df["recorded_at"].dt.tz_convert(
        "Asia/Kolkata"
    )

    df["hour"] = local_time.dt.hour
    df["day_of_week"] = local_time.dt.dayofweek

    df["is_weekend"] = (
        df["day_of_week"] >= 5
    ).astype(int)

    df["hour_sin"] = np.sin(
        2 * np.pi * df["hour"] / 24
    )

    df["hour_cos"] = np.cos(
        2 * np.pi * df["hour"] / 24
    )

    grouped = df.groupby("space_id")[
        "occupancy_count"
    ]

    df["lag_24"] = grouped.shift(24)
    df["lag_168"] = grouped.shift(168)

    return df.dropna(subset=FEATURES)


def train_model(df):
    data = prepare_features(df)

    timestamps = sorted(
        data["recorded_at"].unique()
    )

    split_index = int(len(timestamps) * 0.8)
    cutoff = timestamps[split_index]

    train = data[data["recorded_at"] < cutoff]
    test = data[data["recorded_at"] >= cutoff]

    X_train = train[FEATURES]
    y_train = train["occupancy_count"]

    X_test = test[FEATURES]
    y_test = test["occupancy_count"]

    model = RandomForestRegressor(
        n_estimators=100,
        max_depth=15,
        min_samples_leaf=3,
        random_state=42,
        n_jobs=-1,
    )

    model.fit(X_train, y_train)

    predictions = np.maximum(
        0, model.predict(X_test)
    )

    metrics = {
        "mae": round(
            float(mean_absolute_error(
                y_test, predictions
            )), 4
        ),
        "rmse": round(
            float(np.sqrt(mean_squared_error(
                y_test, predictions
            ))), 4
        ),
        "r2": round(
            float(r2_score(
                y_test, predictions
            )), 4
        ),
        "training_samples": len(train),
        "testing_samples": len(test),
    }

    return model, metrics

def forecast_next_24_hours(model, df):
    df = df.copy()

    df["recorded_at"] = pd.to_datetime(
        df["recorded_at"], utc=True
    )

    forecasts = []

    for space_id, group in df.groupby("space_id"):

        group = group.sort_values("recorded_at")

        capacity = int(group["capacity"].iloc[-1])
        latest_time = group["recorded_at"].iloc[-1]

        history = dict(
            zip(
                group["recorded_at"],
                group["occupancy_count"],
            )
        )

        feature_rows = []
        future_times = []

        for step in range(1, 25):

            timestamp = latest_time + pd.Timedelta(
                hours=step
            )

            local_time = timestamp.tz_convert(
                "Asia/Kolkata"
            )

            hour = local_time.hour
            day_of_week = local_time.dayofweek

            lag_24 = history.get(
                timestamp - pd.Timedelta(hours=24)
            )

            lag_168 = history.get(
                timestamp - pd.Timedelta(hours=168)
            )

            if lag_24 is None or lag_168 is None:
                continue

            feature_rows.append({
                "space_id": space_id,
                "capacity": capacity,
                "hour": hour,
                "day_of_week": day_of_week,
                "is_weekend": int(day_of_week >= 5),
                "hour_sin": np.sin(
                    2 * np.pi * hour / 24
                ),
                "hour_cos": np.cos(
                    2 * np.pi * hour / 24
                ),
                "lag_24": lag_24,
                "lag_168": lag_168,
            })

            future_times.append(timestamp)

        if not feature_rows:
            continue

        X = pd.DataFrame(feature_rows)[FEATURES]

        predictions = model.predict(X)

        for timestamp, prediction in zip(
            future_times, predictions
        ):

            predicted_count = max(
                0, round(float(prediction))
            )

            utilization = round(
                predicted_count / capacity * 100,
                2,
            )

            forecasts.append({
                "space_id": int(space_id),
                "recorded_at": timestamp.isoformat(),
                "predicted_occupancy": predicted_count,
                "capacity": capacity,
                "predicted_utilization": utilization,
                "overcrowding_risk": (
                    predicted_count > capacity
                ),
            })

    return forecasts