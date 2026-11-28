"""
Security access anomaly detection using Isolation Forest.
"""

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
    "hour_sin",
    "hour_cos",
    "is_weekend",
    "is_restricted",
    "is_entry",
    "is_denied",
    "is_authorized",
    "is_employee",
    "is_visitor",
    "is_unknown",
    "is_after_hours",
    "attempts_last_5min",
    "denials_last_5min",
]


def prepare_features(df):

    df = df.copy()

    df["recorded_at"] = pd.to_datetime(
        df["recorded_at"],
        utc=True,
    )

    df = df.sort_values(
        ["recorded_at", "event_id"]
    ).reset_index(drop=True)

    local_time = df["recorded_at"].dt.tz_convert(
        "Asia/Kolkata"
    )

    hour = (
        local_time.dt.hour
        + local_time.dt.minute / 60
    )

    df["hour_sin"] = np.sin(
        2 * np.pi * hour / 24
    )

    df["hour_cos"] = np.cos(
        2 * np.pi * hour / 24
    )

    df["is_weekend"] = (
        local_time.dt.dayofweek >= 5
    ).astype(int)

    df["is_restricted"] = (
        df["is_restricted"].astype(int)
    )

    df["is_entry"] = (
        df["direction"] == "ENTRY"
    ).astype(int)

    df["is_denied"] = (
        df["access_result"] == "DENIED"
    ).astype(int)

    df["is_authorized"] = (
        df["is_authorized"].astype(int)
    )

    df["is_employee"] = (
        df["person_type"] == "EMPLOYEE"
    ).astype(int)

    df["is_visitor"] = (
        df["person_type"] == "VISITOR"
    ).astype(int)

    df["is_unknown"] = (
        df["person_type"] == "UNKNOWN"
    ).astype(int)

    df["is_after_hours"] = (
        (local_time.dt.hour < 6)
        | (local_time.dt.hour >= 22)
    ).astype(int)

    df["attempts_last_5min"] = 0
    df["denials_last_5min"] = 0

    for _, group in df.groupby(
        ["facility_id", "person_code"]
    ):

        indices = group.index.to_numpy()

        timestamps = (
            group["recorded_at"].tolist()
        )

        denied = group["is_denied"].to_numpy()

        left = 0
        denial_count = 0

        for right in range(len(group)):

            denial_count += denied[right]

            while (
                timestamps[right]
                - timestamps[left]
            ).total_seconds() > 300:

                denial_count -= denied[left]
                left += 1

            df.at[
                indices[right],
                "attempts_last_5min",
            ] = right - left + 1

            df.at[
                indices[right],
                "denials_last_5min",
            ] = denial_count

    # Reconstructed synthetic labels.
    # Used for evaluation only.

    df["ground_truth"] = (
        (df["is_authorized"] == 0)
        | (
            (df["is_employee"] == 1)
            & (df["is_after_hours"] == 1)
            & (df["is_entry"] == 1)
        )
    ).astype(int)

    return df


def train_model(df):

    prepared = prepare_features(df)

    timestamps = (
        prepared["recorded_at"]
        .drop_duplicates()
        .sort_values()
        .tolist()
    )

    if len(timestamps) < 2:
        raise ValueError(
            "Insufficient security event history."
        )

    cutoff_index = min(
        len(timestamps) - 1,
        max(1, int(len(timestamps) * 0.70)),
    )

    cutoff = timestamps[cutoff_index]

    train = prepared[
        prepared["recorded_at"] < cutoff
    ].copy()

    test = prepared[
        prepared["recorded_at"] >= cutoff
    ].copy()

    model = IsolationForest(
        n_estimators=200,
        contamination=0.04,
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

    actual = test["ground_truth"]

    tn, fp, fn, tp = confusion_matrix(
        actual,
        predicted_anomalies,
        labels=[0, 1],
    ).ravel()

    metrics = {
        "algorithm": "Isolation Forest",

        "accuracy": round(
            accuracy_score(
                actual,
                predicted_anomalies,
            ) * 100,
            2,
        ),

        "precision": round(
            precision_score(
                actual,
                predicted_anomalies,
                zero_division=0,
            ) * 100,
            2,
        ),

        "recall": round(
            recall_score(
                actual,
                predicted_anomalies,
                zero_division=0,
            ) * 100,
            2,
        ),

        "f1_score": round(
            f1_score(
                actual,
                predicted_anomalies,
                zero_division=0,
            ) * 100,
            2,
        ),

        "training_samples": len(train),

        "testing_samples": len(test),

        "total_ground_truth_anomalies": int(
            prepared["ground_truth"].sum()
        ),

        "actual_test_anomalies": int(
            actual.sum()
        ),

        "predicted_test_anomalies": int(
            predicted_anomalies.sum()
        ),

        "true_positives": int(tp),

        "true_negatives": int(tn),

        "false_positives": int(fp),

        "false_negatives": int(fn),
    }

    return model, metrics


def detect_anomalies(model, df):

    prepared = prepare_features(df)

    prepared["ml_prediction"] = model.predict(
        prepared[FEATURES]
    )

    prepared["anomaly_score"] = (
        -model.decision_function(
            prepared[FEATURES]
        )
    )

    prepared["is_anomaly"] = (
        prepared["ml_prediction"] == -1
    )

    return prepared