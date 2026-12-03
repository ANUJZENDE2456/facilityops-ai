from pathlib import Path
from functools import lru_cache
from pydantic import BaseModel, Field
from app.services import occupancy_ai_agent

import joblib
import pandas as pd

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Facility, Space, OccupancyReading

from app.agents.occupancy_agent import OccupancyAgent
from app.services.occupancy_analytics import OccupancyAnalytics
from app.services.occupancy_alert_service import OccupancyAlertService
from app.ml.occupancy_forecast import forecast_next_24_hours


router = APIRouter(
    prefix="/occupancy",
    tags=["Occupancy"],
)


MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "artifacts"
    / "occupancy"
    / "occupancy_forecast.joblib"
)


@lru_cache(maxsize=1)
def load_model():

    if not MODEL_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail="Occupancy forecasting model unavailable",
        )

    return joblib.load(MODEL_PATH)


def validate_facility(facility_id, db):

    facility = db.get(Facility, facility_id)

    if not facility:
        raise HTTPException(
            status_code=404,
            detail="Facility not found",
        )

    return facility


def validate_result(result):

    if "error" in result:
        raise HTTPException(
            status_code=404,
            detail=result["error"],
        )

    return result


@router.get("/facilities/{facility_id}/analyze")
def analyze_facility(
    facility_id: int,
    db: Session = Depends(get_db),
):

    return validate_result(
        OccupancyAgent(db).analyze_facility(facility_id)
    )


@router.get("/spaces/{space_id}/analyze")
def analyze_space(
    space_id: int,
    db: Session = Depends(get_db),
):

    return validate_result(
        OccupancyAgent(db).analyze_space(space_id)
    )


@router.get("/facilities/{facility_id}/utilization")
def utilization_summary(
    facility_id: int,
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
):

    validate_facility(facility_id, db)

    return validate_result(
        OccupancyAnalytics(db).utilization_summary(
            facility_id, days
        )
    )


@router.get("/facilities/{facility_id}/heatmap")
def occupancy_heatmap(
    facility_id: int,
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
):

    validate_facility(facility_id, db)

    return validate_result(
        OccupancyAnalytics(db).heatmap(
            facility_id, days
        )
    )


@router.get("/facilities/{facility_id}/recommendations")
def occupancy_recommendations(
    facility_id: int,
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
):

    validate_facility(facility_id, db)

    return validate_result(
        OccupancyAnalytics(db).recommendations(
            facility_id, days
        )
    )


@router.get("/facilities/{facility_id}/alerts")
def occupancy_alerts(
    facility_id: int,
    db: Session = Depends(get_db),
):

    validate_facility(facility_id, db)

    return OccupancyAlertService(db).get_alerts(
        facility_id
    )


@router.post("/facilities/{facility_id}/alerts/generate")
def generate_occupancy_alerts(
    facility_id: int,
    db: Session = Depends(get_db),
):

    validate_facility(facility_id, db)

    return OccupancyAlertService(db).generate_alerts(
        facility_id
    )


@router.patch("/alerts/{alert_id}/resolve")
def resolve_occupancy_alert(
    alert_id: int,
    db: Session = Depends(get_db),
):

    return validate_result(
        OccupancyAlertService(db).resolve_alert(alert_id)
    )


@router.get("/facilities/{facility_id}/forecast")
def occupancy_forecast(
    facility_id: int,
    db: Session = Depends(get_db),
):

    facility = validate_facility(facility_id, db)

    rows = db.execute(
        select(
            OccupancyReading.space_id,
            OccupancyReading.recorded_at,
            OccupancyReading.occupancy_count,
            Space.capacity,
            Space.space_name,
            Space.space_code,
        )
        .join(
            Space,
            Space.id == OccupancyReading.space_id,
        )
        .where(Space.facility_id == facility_id)
        .where(Space.status == "ACTIVE")
    ).all()

    df = pd.DataFrame(
        rows,
        columns=[
            "space_id",
            "recorded_at",
            "occupancy_count",
            "capacity",
            "space_name",
            "space_code",
        ],
    )

    if df.empty:
        raise HTTPException(
            status_code=404,
            detail="No occupancy readings available",
        )

    artifact = load_model()

    forecasts = forecast_next_24_hours(
        artifact["model"], df
    )

    spaces = (
        df.drop_duplicates("space_id")
        .set_index("space_id")
        .to_dict("index")
    )

    for forecast in forecasts:

        info = spaces[forecast["space_id"]]

        forecast["space_name"] = info["space_name"]
        forecast["space_code"] = info["space_code"]

    return {
        "facility_id": facility_id,
        "facility_name": facility.name,
        "algorithm": "Random Forest Regressor",
        "forecast_hours": 24,
        "total_forecasts": len(forecasts),
        "model_metrics": artifact["metrics"],
        "forecasts": forecasts,
    }

class OccupancyQuestion(BaseModel):
   question: str = Field(min_length=1, max_length=1000)


@router.post("/facilities/{facility_id}/ask")
def ask_occupancy_agent(
    facility_id: int,
    body: OccupancyQuestion,
    db: Session = Depends(get_db),
):

    validate_facility(facility_id, db)

    analysis = OccupancyAgent(db).analyze_facility(
        facility_id
    )

    analytics = OccupancyAnalytics(db)

    utilization = analytics.utilization_summary(
        facility_id, 30
    )

    recommendations = analytics.recommendations(
        facility_id, 30
    )

    alerts = OccupancyAlertService(db).get_alerts(
        facility_id
    )

    try:
        forecast = occupancy_forecast(facility_id, db)
    except HTTPException:
        forecast = None

    context = occupancy_ai_agent.build_context(
        analysis,
        utilization,
        recommendations,
        alerts,
        forecast,
    )

    result = occupancy_ai_agent.answer(
        body.question,
        context,
    )

    return {
        "facility_id": facility_id,
        "question": body.question,
        **result,
    }