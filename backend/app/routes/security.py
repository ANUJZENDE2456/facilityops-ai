from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
)

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Facility

from app.agents.security_agent import SecurityAgent
from app.services.security_analytics import SecurityAnalytics
from app.services.security_alert_service import (
    SecurityAlertService,
)
from app.services.security_ai_agent import (
    answer as security_ai_answer,
)


router = APIRouter(
    prefix="/security",
    tags=["Security"],
)


class AlertStatusUpdate(BaseModel):

    status: Literal[
        "OPEN",
        "INVESTIGATING",
        "RESOLVED",
        "FALSE_POSITIVE",
    ]

    investigation_notes: str | None = Field(
        default=None,
        max_length=5000,
    )


def validate_facility(db, facility_id):

    facility = db.get(Facility, facility_id)

    if not facility:

        raise HTTPException(
            status_code=404,
            detail="Facility not found",
        )

    return facility


def validate_result(result):

    if "error" in result:

        message = result["error"]

        status_code = (
            404
            if "not found" in message.lower()
            else 400
        )

        raise HTTPException(
            status_code=status_code,
            detail=message,
        )

    return result


# 1. Security overview and anomaly detection

@router.get("/facilities/{facility_id}/analyze")
def analyze_facility(
    facility_id: int,
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
):

    validate_facility(db, facility_id)

    return validate_result(
        SecurityAgent(db).analyze_facility(
            facility_id,
            days=days,
        )
    )


# 2. Access control analytics

@router.get("/facilities/{facility_id}/access")
def access_analytics(
    facility_id: int,
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
):

    return validate_result(
        SecurityAnalytics(db).access_analytics(
            facility_id,
            days=days,
        )
    )


# 3. CCTV event analytics

@router.get("/facilities/{facility_id}/cctv")
def cctv_analytics(
    facility_id: int,
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
):

    return validate_result(
        SecurityAnalytics(db).cctv_analytics(
            facility_id,
            days=days,
        )
    )


# 4. Visitor analytics

@router.get("/facilities/{facility_id}/visitors")
def visitor_analytics(
    facility_id: int,
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
):

    return validate_result(
        SecurityAnalytics(db).visitor_analytics(
            facility_id,
            days=days,
        )
    )


# 5. Visitor movement timeline

@router.get(
    "/facilities/{facility_id}/visitors/"
    "{visitor_code}/movement"
)
def visitor_movement(
    facility_id: int,
    visitor_code: str,
    db: Session = Depends(get_db),
):

    return validate_result(
        SecurityAnalytics(db).visitor_movement(
            facility_id,
            visitor_code,
        )
    )


# 6. List persistent security alerts

@router.get("/facilities/{facility_id}/alerts")
def get_alerts(
    facility_id: int,
    status: Literal[
        "OPEN",
        "INVESTIGATING",
        "RESOLVED",
        "FALSE_POSITIVE",
    ] | None = None,
    severity: Literal[
        "CRITICAL",
        "HIGH",
        "MEDIUM",
        "LOW",
    ] | None = None,
    alert_type: str | None = None,
    db: Session = Depends(get_db),
):

    return validate_result(
        SecurityAlertService(db).get_alerts(
            facility_id,
            status=status,
            severity=severity,
            alert_type=alert_type,
        )
    )


# 7. Generate and persist security alerts

@router.post(
    "/facilities/{facility_id}/alerts/generate"
)
def generate_alerts(
    facility_id: int,
    days: int = Query(90, ge=1, le=90),
    db: Session = Depends(get_db),
):

    validate_facility(db, facility_id)

    return validate_result(
        SecurityAlertService(db).generate_alerts(
            facility_id,
            days=days,
        )
    )


# 8. Individual alert investigation details

@router.get("/alerts/{alert_id}")
def get_alert(
    alert_id: int,
    db: Session = Depends(get_db),
):

    return validate_result(
        SecurityAlertService(db).get_alert(
            alert_id
        )
    )


# 9. Update investigation status

@router.patch("/alerts/{alert_id}/status")
def update_alert_status(
    alert_id: int,
    payload: AlertStatusUpdate,
    db: Session = Depends(get_db),
):

    return validate_result(
        SecurityAlertService(db).update_status(
            alert_id,
            status=payload.status,
            investigation_notes=(
                payload.investigation_notes
            ),
        )
    )

class SecurityQuestion(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=1000,
    )


@router.post("/facilities/{facility_id}/ask")
def ask_security_agent(
    facility_id: int,
    payload: SecurityQuestion,
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
):

    validate_facility(db, facility_id)

    return validate_result(
        security_ai_answer(
            db,
            facility_id,
            question=payload.question,
            days=days,
        )
    )