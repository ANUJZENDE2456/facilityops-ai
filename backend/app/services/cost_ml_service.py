from datetime import datetime, timedelta
from pathlib import Path
from functools import lru_cache
from zoneinfo import ZoneInfo

import joblib
import pandas as pd

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Facility, OperationalExpense

from app.ml.cost_anomaly import detect_anomalies

from app.ml.cost_forecast import (
    prepare_daily_data,
    forecast_daily,
)


IST = ZoneInfo("Asia/Kolkata")

ARTIFACT_DIR = (
    Path(__file__).resolve().parents[2]
    / "artifacts"
    / "cost"
)


@lru_cache(maxsize=2)
def load_model(filename):
    path = ARTIFACT_DIR / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Model artifact not found: {filename}"
        )

    return joblib.load(path)


class CostMLService:

    def __init__(self, db: Session):
        self.db = db

    def get_facility(self, facility_id):
        facility = self.db.get(
            Facility,
            facility_id,
        )

        if facility is None:
            raise ValueError("Facility not found")

        return facility

    def load_expenses(
        self,
        facility_id,
        start_date=None,
        end_date=None,
    ):
        query = (
            select(
                OperationalExpense.id.label(
                    "expense_id"
                ),
                OperationalExpense.facility_id,
                OperationalExpense.category,
                OperationalExpense.subcategory,
                OperationalExpense.description,
                OperationalExpense.amount,
                OperationalExpense.expense_date,
                OperationalExpense.source,
                OperationalExpense.reference_number,
            )
            .where(
                OperationalExpense.facility_id
                == facility_id,
                OperationalExpense.currency
                == "INR",
                OperationalExpense.amount >= 0,
            )
        )

        if start_date is not None:
            query = query.where(
                OperationalExpense.expense_date
                >= start_date
            )

        if end_date is not None:
            query = query.where(
                OperationalExpense.expense_date
                <= end_date
            )

        query = query.order_by(
            OperationalExpense.expense_date,
            OperationalExpense.id,
        )

        rows = self.db.execute(
            query
        ).mappings().all()

        return pd.DataFrame(
            [dict(row) for row in rows]
        )

    def analyze_anomalies(
        self,
        facility_id,
        days=30,
    ):
        facility = self.get_facility(facility_id)

        if not 1 <= days <= 366:
            raise ValueError(
                "Days must be between 1 and 366"
            )

        end = (
            datetime.now(IST).date()
            - timedelta(days=1)
        )

        start = end - timedelta(days=days - 1)

        df = self.load_expenses(
            facility_id,
            start,
            end,
        )

        result = {
            "facility_id": facility.id,
            "facility_name": facility.name,
            "currency": "INR",
            "algorithm": "Isolation Forest",
            "period_days": days,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "total_expenses": len(df),
            "total_anomalies": 0,
            "anomaly_rate": None,
            "flagged_expenditure": 0.0,
            "model_metrics": None,
            "anomalies": [],
            "note": (
                "Anomalies are screening signals, "
                "not confirmed financial irregularities."
            ),
        }

        if df.empty:
            result["status"] = "NO_DATA"
            return result

        artifact = load_model(
            "cost_anomaly.joblib"
        )

        data = detect_anomalies(
            artifact["model"],
            artifact["baselines"],
            df,
        )

        flagged = data[
            data["is_anomaly"]
        ].sort_values(
            "anomaly_score",
            ascending=False,
        )

        anomalies = []

        for row in flagged.itertuples():
            ratio = float(
                row.category_cost_ratio
            )

            if ratio >= 3:
                severity = "HIGH"

            elif ratio >= 1.5:
                severity = "MEDIUM"

            else:
                severity = "LOW"

            anomalies.append({
                "expense_id": int(row.expense_id),
                "category": row.category,
                "subcategory": row.subcategory,
                "description": row.description,
                "expense_date": (
                    row.expense_date.date().isoformat()
                ),
                "amount": round(
                    float(row.amount),
                    2,
                ),
                "typical_category_cost": round(
                    float(row.median_cost),
                    2,
                ),
                "cost_ratio": round(ratio, 2),
                "anomaly_score": round(
                    float(row.anomaly_score),
                    6,
                ),
                "severity": severity,
                "source": row.source,
                "reference_number": (
                    row.reference_number
                ),
                "recommended_action": (
                    "Review supporting expense records "
                    "and validate the operational reason "
                    "for unusual expenditure."
                ),
            })

        result.update({
            "status": "AVAILABLE",
            "total_anomalies": len(anomalies),
            "anomaly_rate": round(
                len(anomalies) / len(df) * 100,
                2,
            ),
            "flagged_expenditure": round(
                float(flagged["amount"].sum()),
                2,
            ),
            "model_metrics": artifact["metrics"],
            "anomalies": anomalies,
        })

        return result

    def forecast_expenditure(
        self,
        facility_id,
        days=30,
    ):
        facility = self.get_facility(facility_id)

        if not 1 <= days <= 30:
            raise ValueError(
                "Forecast days must be between 1 and 30"
            )

        today = datetime.now(IST).date()
        yesterday = today - timedelta(days=1)

        df = self.load_expenses(
            facility_id,
            end_date=yesterday,
        )

        if df.empty:
            return {
                "facility_id": facility.id,
                "facility_name": facility.name,
                "status": "NO_DATA",
                "forecasts": [],
            }

        daily = prepare_daily_data(df)

        latest_date = (
            daily["expense_date"].max().date()
        )

        data_age_days = (
            yesterday - latest_date
        ).days

        artifact = load_model(
            "cost_forecast.joblib"
        )

        forecasts = forecast_daily(
            artifact["model"],
            daily,
            days=days,
        )

        predicted_total = round(
            sum(
                row["predicted_cost"]
                for row in forecasts
            ),
            2,
        )

        historical = daily.tail(days)

        historical_total = round(
            float(
                historical["daily_cost"].sum()
            ),
            2,
        )

        change_percent = None

        if (
            len(historical) == days
            and historical_total > 0
        ):
            change_percent = round(
                (
                    predicted_total
                    - historical_total
                )
                / historical_total * 100,
                2,
            )

        return {
            "facility_id": facility.id,
            "facility_name": facility.name,
            "status": (
                "STALE_HISTORY"
                if data_age_days > 0
                else "AVAILABLE"
            ),
            "currency": "INR",
            "algorithm": (
                "Random Forest Regressor"
            ),
            "forecast_days": days,
            "total_forecasts": len(forecasts),
            "latest_expense_date": (
                latest_date.isoformat()
            ),
            "data_age_days": data_age_days,
            "forecast_start": (
                forecasts[0]["expense_date"]
            ),
            "forecast_end": (
                forecasts[-1]["expense_date"]
            ),
            "predicted_total_expenditure": (
                predicted_total
            ),
            "predicted_average_daily_cost": round(
                predicted_total / days,
                2,
            ),
            "historical_period_expenditure": (
                historical_total
            ),
            "historical_period_days": (
                len(historical)
            ),
            "predicted_change_percent": (
                change_percent
            ),
            "model_metrics": artifact["metrics"],
            "forecasts": forecasts,
            "note": (
                "Forecast begins after the latest "
                "available expense date. Predictions "
                "are estimates based on historical "
                "demonstration data."
            ),
        }