import json
from pathlib import Path

import joblib
import pandas as pd

from sqlalchemy import select

from app.database import SessionLocal
from app.models import AccessEvent, AccessPoint
from app.ml.security_anomaly import FEATURES, train_model


ARTIFACT_DIR = (
    Path(__file__).resolve().parents[1]
    / "artifacts"
    / "security"
)


def load_security_data(db):

    statement = (
        select(
            AccessEvent.id.label("event_id"),
            AccessPoint.facility_id,
            AccessEvent.access_point_id,
            AccessEvent.person_code,
            AccessEvent.person_type,
            AccessEvent.access_method,
            AccessEvent.direction,
            AccessEvent.access_result,
            AccessEvent.is_authorized,
            AccessEvent.recorded_at,
            AccessPoint.is_restricted,
        )
        .join(
            AccessPoint,
            AccessEvent.access_point_id == AccessPoint.id,
        )
        .order_by(
            AccessEvent.recorded_at,
            AccessEvent.id,
        )
    )

    rows = db.execute(statement).mappings().all()

    return pd.DataFrame([dict(row) for row in rows])


def main():

    db = SessionLocal()

    try:
        df = load_security_data(db)
    finally:
        db.close()

    if df.empty:
        raise RuntimeError("No security access events found.")

    print("=" * 60)
    print("SECURITY ANOMALY DETECTION TRAINING")
    print("=" * 60)

    print(f"Total access events: {len(df)}")
    print(f"Total facilities: {df['facility_id'].nunique()}")
    print(f"Total access points: {df['access_point_id'].nunique()}")
    print(f"ML features: {len(FEATURES)}")

    print("\nTraining Isolation Forest...")

    model, metrics = train_model(df)

    print("\n========== MODEL EVALUATION ==========")

    for key, value in metrics.items():
        print(f"{key}: {value}")

    expected_anomalies = 1369
    reconstructed = metrics["total_ground_truth_anomalies"]

    print("\n========== LABEL VERIFICATION ==========")

    print(f"Originally injected anomalies: {expected_anomalies}")
    print(f"Reconstructed anomaly labels: {reconstructed}")

    if reconstructed == expected_anomalies:
        print("[PASS] Anomaly counts match.")
    else:
        print("[WARNING] Anomaly counts differ.")

    metrics["label_source"] = (
        "Reconstructed synthetic scenario rules"
    )

    metrics["evaluation_split"] = "Chronological 70/30"

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    model_path = ARTIFACT_DIR / "security_anomaly.joblib"
    metrics_path = ARTIFACT_DIR / "metrics.json"

    joblib.dump(
        {
            "model": model,
            "features": FEATURES,
            "metrics": metrics,
        },
        model_path,
    )

    with open(metrics_path, "w", encoding="utf-8") as file:
        json.dump(metrics, file, indent=4)

    print("\n========== ARTIFACTS ==========")

    print(f"Model saved: {model_path}")
    print(f"Metrics saved: {metrics_path}")
    print(f"Model size: {model_path.stat().st_size / (1024 ** 2):.2f} MiB")

    print("\nSecurity model training completed.")


if __name__ == "__main__":
    main()