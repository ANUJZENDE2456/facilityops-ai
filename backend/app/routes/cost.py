from datetime import date, datetime, timedelta
from typing import Literal, Optional
from zoneinfo import ZoneInfo

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
)

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import SessionLocal

from app.models import Facility

from app.agents.cost_agent import CostAgent

from app.services.cost_analytics import CostAnalytics

from app.services.vendor_optimization import (
    VendorOptimization,
)

from app.services.roi_analytics import ROIAnalytics

from app.services.cost_ml_service import CostMLService

from app.services.cost_recommendation_service import (
    CostRecommendationService,
)

from app.services.cost_ai_agent import answer


router = APIRouter(
    prefix="/cost",
    tags=["Cost Optimization"],
)

IST = ZoneInfo("Asia/Kolkata")


# ==============================
# DATABASE DEPENDENCY
# ==============================

def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# ==============================
# REQUEST SCHEMAS
# ==============================

class CostQuestion(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=1000,
    )


class RecommendationStatusUpdate(BaseModel):
    status: Literal[
        "APPROVED",
        "REJECTED",
        "IN_PROGRESS",
        "IMPLEMENTED",
    ]

    notes: str = Field(
        ...,
        min_length=1,
        max_length=2000,
    )


# ==============================
# VALIDATION HELPERS
# ==============================

def validate_facility(db, facility_id):
    facility = db.get(
        Facility,
        facility_id,
    )

    if facility is None:
        raise HTTPException(
            status_code=404,
            detail="Facility not found",
        )

    return facility


def handle_service_error(exc):
    message = str(exc)

    if message in {
        "Facility not found",
        "Investment not found",
        "Recommendation not found",
    }:
        raise HTTPException(
            status_code=404,
            detail=message,
        )

    raise HTTPException(
        status_code=400,
        detail=message,
    )


# ==============================
# COST AGENT OVERVIEW
# ==============================

@router.get("/facilities/{facility_id}/analyze")
def analyze_facility(
    facility_id: int,
    days: int = Query(30, ge=1, le=366),
    db: Session = Depends(get_db),
):
    validate_facility(db, facility_id)

    try:
        return CostAgent(db).analyze_facility(
            facility_id,
            days=days,
        )

    except ValueError as exc:
        handle_service_error(exc)


# ==============================
# EXPENDITURE ANALYTICS
# ==============================

@router.get("/facilities/{facility_id}/expenditure")
def expenditure_summary(
    facility_id: int,
    days: int = Query(30, ge=1, le=366),
    db: Session = Depends(get_db),
):
    validate_facility(db, facility_id)

    return CostAnalytics(db).expenditure_summary(
        facility_id,
        days=days,
    )


@router.get("/facilities/{facility_id}/monthly-trends")
def monthly_trends(
    facility_id: int,
    months: int = Query(12, ge=1, le=24),
    db: Session = Depends(get_db),
):
    validate_facility(db, facility_id)

    return CostAnalytics(db).monthly_trends(
        facility_id,
        months=months,
    )


# ==============================
# BUDGET COMPLIANCE
# ==============================

@router.get("/facilities/{facility_id}/budget")
def budget_compliance(
    facility_id: int,
    year: Optional[int] = Query(
        None,
        ge=2000,
        le=2100,
    ),
    month: Optional[int] = Query(
        None,
        ge=1,
        le=12,
    ),
    db: Session = Depends(get_db),
):
    validate_facility(db, facility_id)

    return CostAnalytics(db).budget_compliance(
        facility_id,
        year=year,
        month=month,
    )


# ==============================
# VENDOR OPTIMIZATION
# ==============================

@router.get("/facilities/{facility_id}/vendors")
def vendor_analysis(
    facility_id: int,
    db: Session = Depends(get_db),
):
    validate_facility(db, facility_id)

    return VendorOptimization(db).analyze_facility(
        facility_id
    )


@router.get("/facilities/{facility_id}/vendor-expenditure")
def vendor_expenditure(
    facility_id: int,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    validate_facility(db, facility_id)

    if end_date is None:
        end_date = (
            datetime.now(IST).date()
            - timedelta(days=1)
        )

    if start_date is None:
        start_date = (
            end_date - timedelta(days=29)
        )

    if start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Invalid date range",
        )

    if (end_date - start_date).days > 365:
        raise HTTPException(
            status_code=400,
            detail="Maximum date range is 366 days",
        )

    return VendorOptimization(db).vendor_expenditure(
        facility_id,
        start_date,
        end_date,
    )


# ==============================
# ML ANOMALY DETECTION
# ==============================

@router.get("/facilities/{facility_id}/anomalies")
def expense_anomalies(
    facility_id: int,
    days: int = Query(30, ge=1, le=366),
    db: Session = Depends(get_db),
):
    validate_facility(db, facility_id)

    try:
        return CostMLService(db).analyze_anomalies(
            facility_id,
            days=days,
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="Cost anomaly model unavailable",
        )

    except ValueError as exc:
        handle_service_error(exc)


# ==============================
# ML COST FORECASTING
# ==============================

@router.get("/facilities/{facility_id}/forecast")
def expenditure_forecast(
    facility_id: int,
    days: int = Query(30, ge=1, le=30),
    db: Session = Depends(get_db),
):
    validate_facility(db, facility_id)

    try:
        return CostMLService(db).forecast_expenditure(
            facility_id,
            days=days,
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="Cost forecast model unavailable",
        )

    except ValueError as exc:
        handle_service_error(exc)


# ==============================
# ROI ANALYTICS
# ==============================

@router.get("/facilities/{facility_id}/roi")
def facility_roi(
    facility_id: int,
    db: Session = Depends(get_db),
):
    validate_facility(db, facility_id)

    return ROIAnalytics(db).analyze_facility(
        facility_id
    )


@router.get("/investments/{investment_id}")
def investment_details(
    investment_id: int,
    db: Session = Depends(get_db),
):
    try:
        return ROIAnalytics(db).get_investment(
            investment_id
        )

    except ValueError as exc:
        handle_service_error(exc)


# ==============================
# RECOMMENDATION MANAGEMENT
# ==============================

@router.get("/facilities/{facility_id}/recommendations")
def get_recommendations(
    facility_id: int,
    status: Optional[
        Literal[
            "PROPOSED",
            "APPROVED",
            "REJECTED",
            "IN_PROGRESS",
            "IMPLEMENTED",
        ]
    ] = None,
    priority: Optional[
        Literal[
            "CRITICAL",
            "HIGH",
            "MEDIUM",
            "LOW",
        ]
    ] = None,
    category: Optional[str] = Query(
        None,
        max_length=50,
    ),
    db: Session = Depends(get_db),
):
    validate_facility(db, facility_id)

    return CostRecommendationService(
        db
    ).get_recommendations(
        facility_id,
        status=status,
        priority=priority,
        category=category,
    )


@router.post(
    "/facilities/{facility_id}/recommendations/generate"
)
def generate_recommendations(
    facility_id: int,
    days: int = Query(30, ge=1, le=366),
    db: Session = Depends(get_db),
):
    validate_facility(db, facility_id)

    try:
        return CostRecommendationService(
            db
        ).generate_recommendations(
            facility_id,
            days=days,
        )

    except ValueError as exc:
        handle_service_error(exc)


@router.get("/recommendations/{recommendation_id}")
def recommendation_details(
    recommendation_id: int,
    db: Session = Depends(get_db),
):
    try:
        return CostRecommendationService(
            db
        ).get_recommendation(
            recommendation_id
        )

    except ValueError as exc:
        handle_service_error(exc)


@router.patch(
    "/recommendations/{recommendation_id}/status"
)
def update_recommendation_status(
    recommendation_id: int,
    payload: RecommendationStatusUpdate,
    db: Session = Depends(get_db),
):
    try:
        return CostRecommendationService(
            db
        ).update_status(
            recommendation_id,
            new_status=payload.status,
            notes=payload.notes,
        )

    except ValueError as exc:
        handle_service_error(exc)


# ==============================
# COST AI AGENT
# ==============================

@router.post("/facilities/{facility_id}/ask")
def ask_cost_agent(
    facility_id: int,
    payload: CostQuestion,
    days: int = Query(30, ge=1, le=366),
    db: Session = Depends(get_db),
):
    validate_facility(db, facility_id)

    try:
        return answer(
            db,
            facility_id=facility_id,
            question=payload.question,
            days=days,
        )

    except ValueError as exc:
        handle_service_error(exc)