import numpy as np
import pandas as pd

from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)


FEATURES = [
    "amount_log",
    "day_of_week",
    "month",
    "is_weekend",
    "category_cost_ratio",
    "category_cost_deviation",
]

GROUP_COLUMNS = [
    "facility_id",
    "category",
]


def prepare_features(df):
    data = df.copy()

    data["expense_date"] = pd.to_datetime(
        data["expense_date"]
    )

    data["amount"] = data["amount"].astype(float)

    data = data.sort_values(
        ["expense_date", "expense_id"]
    ).reset_index(drop=True)

    data["amount_log"] = np.log1p(
        data["amount"]
    )

    data["day_of_week"] = (
        data["expense_date"].dt.dayofweek
    )

    data["month"] = (
        data["expense_date"].dt.month
    )

    data["is_weekend"] = (
        data["day_of_week"] >= 5
    ).astype(int)

    return data


def build_baselines(data):
    baselines = (
        data.groupby(GROUP_COLUMNS)["amount"]
        .agg(
            median_cost="median",
            cost_std="std",
        )
        .reset_index()
    )

    baselines["cost_std"] = (
        baselines["cost_std"]
        .fillna(1.0)
        .clip(lower=1.0)
    )

    return baselines


def apply_baselines(data, baselines):
    result = data.merge(
        baselines,
        on=GROUP_COLUMNS,
        how="left",
        validate="many_to_one",
    )

    result["median_cost"] = (
        result["median_cost"]
        .fillna(1.0)
        .clip(lower=1.0)
    )

    result["cost_std"] = (
        result["cost_std"]
        .fillna(1.0)
        .clip(lower=1.0)
    )

    result["category_cost_ratio"] = (
        result["amount"]
        / result["median_cost"]
    )

    result["category_cost_deviation"] = (
        result["amount"] - result["median_cost"]
    ) / result["cost_std"]

    return result


def train_model(df):
    data = prepare_features(df)

    dates = sorted(
        data["expense_date"].unique()
    )

    if len(dates) < 30:
        raise ValueError(
            "At least 30 days of expense data required."
        )

    split_index = int(len(dates) * 0.7)
    split_date = dates[split_index]

    train = data[
        data["expense_date"] < split_date
    ].copy()

    test = data[
        data["expense_date"] >= split_date
    ].copy()

    # Fit baselines using training data only.
    baselines = build_baselines(train)

    train = apply_baselines(
        train,
        baselines,
    )

    test = apply_baselines(
        test,
        baselines,
    )

    model = IsolationForest(
        n_estimators=200,
        contamination=0.02,
        random_state=42,
        n_jobs=-1,
    )

    model.fit(train[FEATURES])

    predictions = model.predict(
        test[FEATURES]
    )

    predicted_anomalies = (
        predictions == -1
    ).astype(int)

    # Synthetic anomaly labels are used only
    # for evaluation, never as model features.
    actual_anomalies = (
        test["subcategory"] == "UNPLANNED_EXPENSE"
    ).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        actual_anomalies,
        predicted_anomalies,
        labels=[0, 1],
    ).ravel()

    metrics = {
        "algorithm": "Isolation Forest",
        "training_records": len(train),
        "testing_records": len(test),
        "split_date": str(
            pd.Timestamp(split_date).date()
        ),
        "accuracy": round(
            accuracy_score(
                actual_anomalies,
                predicted_anomalies,
            ) * 100,
            2,
        ),
        "precision": round(
            precision_score(
                actual_anomalies,
                predicted_anomalies,
                zero_division=0,
            ) * 100,
            2,
        ),
        "recall": round(
            recall_score(
                actual_anomalies,
                predicted_anomalies,
                zero_division=0,
            ) * 100,
            2,
        ),
        "f1_score": round(
            f1_score(
                actual_anomalies,
                predicted_anomalies,
                zero_division=0,
            ) * 100,
            2,
        ),
        "actual_anomalies": int(
            actual_anomalies.sum()
        ),
        "predicted_anomalies": int(
            predicted_anomalies.sum()
        ),
        "confusion_matrix": {
            "true_negative": int(tn),
            "false_positive": int(fp),
            "false_negative": int(fn),
            "true_positive": int(tp),
        },
    }

    return model, baselines, metrics


def detect_anomalies(model, baselines, df):
    if df.empty:
        return df.copy()

    data = prepare_features(df)

    data = apply_baselines(
        data,
        baselines,
    )

    predictions = model.predict(
        data[FEATURES]
    )

    data["is_anomaly"] = predictions == -1

    data["anomaly_score"] = (
        -model.decision_function(
            data[FEATURES]
        )
    )

    return data