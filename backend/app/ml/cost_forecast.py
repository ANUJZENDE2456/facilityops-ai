import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)


FEATURES = [
    "facility_id",
    "day_of_week",
    "day_of_month",
    "month",
    "is_weekend",
    "month_sin",
    "month_cos",
    "lag_1",
    "lag_7",
    "lag_14",
    "lag_30",
    "rolling_mean_7",
    "rolling_mean_30",
]


def prepare_daily_data(df):
    data = df.copy()

    data["expense_date"] = pd.to_datetime(
        data["expense_date"]
    ).dt.normalize()

    data["amount"] = data["amount"].astype(float)

    daily = (
        data.groupby(
            ["facility_id", "expense_date"],
            as_index=False,
        )["amount"]
        .sum()
        .rename(columns={"amount": "daily_cost"})
        .sort_values(
            ["facility_id", "expense_date"]
        )
        .reset_index(drop=True)
    )

    # Avoid treating missing calendar days as
    # consecutive observations.
    for facility_id, group in daily.groupby(
        "facility_id"
    ):
        gaps = group["expense_date"].diff().dropna()

        if not gaps.eq(pd.Timedelta(days=1)).all():
            raise ValueError(
                f"Missing daily expense data for "
                f"facility {facility_id}"
            )

    return daily


def prepare_features(daily):
    data = daily.copy()

    data = data.sort_values(
        ["facility_id", "expense_date"]
    ).reset_index(drop=True)

    data["day_of_week"] = (
        data["expense_date"].dt.dayofweek
    )

    data["day_of_month"] = (
        data["expense_date"].dt.day
    )

    data["month"] = (
        data["expense_date"].dt.month
    )

    data["is_weekend"] = (
        data["day_of_week"] >= 5
    ).astype(int)

    data["month_sin"] = np.sin(
        2 * np.pi * data["month"] / 12
    )

    data["month_cos"] = np.cos(
        2 * np.pi * data["month"] / 12
    )

    grouped = data.groupby(
        "facility_id"
    )["daily_cost"]

    for lag in [1, 7, 14, 30]:
        data[f"lag_{lag}"] = grouped.shift(lag)

    data["rolling_mean_7"] = grouped.transform(
        lambda values: values.shift(1).rolling(7).mean()
    )

    data["rolling_mean_30"] = grouped.transform(
        lambda values: values.shift(1).rolling(30).mean()
    )

    return data.dropna(
        subset=FEATURES + ["daily_cost"]
    ).reset_index(drop=True)


def calculate_metrics(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    denominator = np.abs(actual).sum()

    return {
        "mae": round(
            float(
                mean_absolute_error(actual, predicted)
            ),
            2,
        ),
        "rmse": round(
            float(
                np.sqrt(
                    mean_squared_error(actual, predicted)
                )
            ),
            2,
        ),
        "r2_score": round(
            float(r2_score(actual, predicted)),
            4,
        ) if len(actual) > 1 else None,
        "wape_percent": round(
            float(
                np.abs(actual - predicted).sum()
                / denominator * 100
            ),
            2,
        ) if denominator > 0 else None,
    }


def train_model(df):
    daily = prepare_daily_data(df)
    data = prepare_features(daily)

    dates = sorted(
        data["expense_date"].unique()
    )

    if len(dates) < 60:
        raise ValueError(
            "Insufficient historical expense data."
        )

    split_date = dates[int(len(dates) * 0.8)]

    train = data[
        data["expense_date"] < split_date
    ].copy()

    test = data[
        data["expense_date"] >= split_date
    ].copy()

    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=12,
        min_samples_leaf=3,
        random_state=42,
        n_jobs=-1,
    )

    model.fit(
        train[FEATURES],
        train["daily_cost"],
    )

    predictions = model.predict(
        test[FEATURES]
    )

    baseline_predictions = test["lag_7"]

    metrics = {
        "algorithm": "Random Forest Regressor",
        "currency": "INR",
        "training_records": len(train),
        "testing_records": len(test),
        "split_date": str(
            pd.Timestamp(split_date).date()
        ),
        "model_metrics": calculate_metrics(
            test["daily_cost"],
            predictions,
        ),
        "weekly_baseline_metrics": calculate_metrics(
            test["daily_cost"],
            baseline_predictions,
        ),
    }

    # Evaluate a genuine 30-day recursive forecast
    # without using future observed expenditure.
    history = daily[
        daily["expense_date"] < split_date
    ].copy()

    recursive = pd.DataFrame(
        forecast_daily(
            model,
            history,
            days=30,
        )
    )

    recursive["expense_date"] = pd.to_datetime(
        recursive["expense_date"]
    )

    evaluation = recursive.merge(
        daily,
        on=["facility_id", "expense_date"],
        how="inner",
    )

    if not evaluation.empty:
        metrics["recursive_30_day_metrics"] = (
            calculate_metrics(
                evaluation["daily_cost"],
                evaluation["predicted_cost"],
            )
        )

        metrics["recursive_evaluation_records"] = (
            len(evaluation)
        )

    return model, metrics


def forecast_daily(model, daily, days=30):
    forecasts = []

    for facility_id, group in daily.groupby(
        "facility_id"
    ):
        group = group.sort_values("expense_date")

        history = {
            pd.Timestamp(row.expense_date):
            float(row.daily_cost)
            for row in group.itertuples()
        }

        last_date = group["expense_date"].max()

        for step in range(1, days + 1):
            target = last_date + pd.Timedelta(
                days=step
            )

            required_dates = [
                target - pd.Timedelta(days=i)
                for i in range(1, 31)
            ]

            if not all(
                day in history
                for day in required_dates
            ):
                raise ValueError(
                    f"Insufficient continuous history "
                    f"for facility {facility_id}"
                )

            features = {
                "facility_id": int(facility_id),
                "day_of_week": target.dayofweek,
                "day_of_month": target.day,
                "month": target.month,
                "is_weekend": int(
                    target.dayofweek >= 5
                ),
                "month_sin": np.sin(
                    2 * np.pi * target.month / 12
                ),
                "month_cos": np.cos(
                    2 * np.pi * target.month / 12
                ),
                "lag_1": history[
                    target - pd.Timedelta(days=1)
                ],
                "lag_7": history[
                    target - pd.Timedelta(days=7)
                ],
                "lag_14": history[
                    target - pd.Timedelta(days=14)
                ],
                "lag_30": history[
                    target - pd.Timedelta(days=30)
                ],
                "rolling_mean_7": np.mean([
                    history[
                        target - pd.Timedelta(days=i)
                    ]
                    for i in range(1, 8)
                ]),
                "rolling_mean_30": np.mean([
                    history[
                        target - pd.Timedelta(days=i)
                    ]
                    for i in range(1, 31)
                ]),
            }

            feature_frame = pd.DataFrame(
                [features],
                columns=FEATURES,
            )

            predicted_cost = max(
                0.0,
                float(model.predict(feature_frame)[0]),
            )

            history[target] = predicted_cost

            forecasts.append({
                "facility_id": int(facility_id),
                "expense_date": target.date().isoformat(),
                "predicted_cost": round(
                    predicted_cost,
                    2,
                ),
                "forecast_day": step,
                "currency": "INR",
            })

    return forecasts