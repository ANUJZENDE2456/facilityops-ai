import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Facility
from app.agents.orchestrator import FacilityOrchestrator
from app.services.orchestration_ai_agent import answer


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/orchestration",
    tags=["Cross-Agent Orchestration"],
)


class AskRequest(BaseModel):

    question: str = Field(
        ...,
        min_length=1,
        max_length=1000,
    )


def validate_facility(db, facility_id):

    facility = db.get(Facility, facility_id)

    if facility is None:
        raise HTTPException(
            status_code=404,
            detail="Facility not found",
        )

    return facility


def handle_error(exc):

    logger.exception("Orchestration request failed")

    if isinstance(exc, ValueError):
        raise HTTPException(
            status_code=400,
            detail="Invalid orchestration request",
        ) from exc

    raise HTTPException(
        status_code=500,
        detail="Orchestration analysis failed",
    ) from exc


# ==========================================
# CAMPUS EXECUTIVE INTELLIGENCE
# ==========================================

@router.get("/campus/analyze")
def analyze_campus(
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
):

    try:

        return FacilityOrchestrator(
            db
        ).analyze_campus(days)

    except Exception as exc:

        handle_error(exc)


# ==========================================
# FACILITY EXECUTIVE INTELLIGENCE
# ==========================================

@router.get("/facilities/{facility_id}/analyze")
def analyze_facility(
    facility_id: int,
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
):

    validate_facility(db, facility_id)

    try:

        result = FacilityOrchestrator(
            db
        ).analyze_facility(
            facility_id,
            days,
        )

        # Avoid sending large raw telemetry datasets
        # to the executive dashboard.
        result.pop("agent_results", None)

        return result

    except Exception as exc:

        handle_error(exc)


# ==========================================
# FACILITY CROSS-AGENT RECOMMENDATIONS
# ==========================================

@router.get("/facilities/{facility_id}/recommendations")
def facility_recommendations(
    facility_id: int,
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
):

    validate_facility(db, facility_id)

    try:

        result = FacilityOrchestrator(
            db
        ).analyze_facility(
            facility_id,
            days,
        )

        return {
            "facility_id": result["facility_id"],
            "facility_name": result["facility_name"],
            "period_days": days,
            "overall_status": result["overall_status"],
            "agent_summary": result["agent_summary"],
            "data_quality": result["data_quality"],
            "total_recommendations": result[
                "total_cross_agent_recommendations"
            ],
            "priority_summary": result["priority_summary"],
            "recommendations": result[
                "cross_agent_recommendations"
            ],
            "requires_human_approval": True,
        }

    except Exception as exc:

        handle_error(exc)


# ==========================================
# CAMPUS CROSS-AGENT RECOMMENDATIONS
# ==========================================

@router.get("/campus/recommendations")
def campus_recommendations(
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
):

    try:

        result = FacilityOrchestrator(
            db
        ).analyze_campus(days)

        return {
            "total_facilities": result["total_facilities"],
            "period_days": days,
            "successful_agent_executions": result[
                "successful_agent_executions"
            ],
            "total_agent_executions": result[
                "total_agent_executions"
            ],
            "total_recommendations": result[
                "total_cross_agent_recommendations"
            ],
            "priority_summary": result["priority_summary"],
            "recommendations": result[
                "cross_agent_recommendations"
            ],
            "requires_human_approval": True,
        }

    except Exception as exc:

        handle_error(exc)


# ==========================================
# FACILITY CENTRAL AI ASSISTANT
# ==========================================

@router.post("/facilities/{facility_id}/ask")
def ask_facility_agent(
    facility_id: int,
    payload: AskRequest,
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
):

    validate_facility(db, facility_id)

    try:

        return answer(
            db=db,
            question=payload.question,
            facility_id=facility_id,
            days=days,
        )

    except Exception as exc:

        handle_error(exc)


# ==========================================
# CAMPUS CENTRAL AI ASSISTANT
# ==========================================

@router.post("/campus/ask")
def ask_campus_agent(
    payload: AskRequest,
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
):

    try:

        return answer(
            db=db,
            question=payload.question,
            facility_id=None,
            days=days,
        )

    except Exception as exc:

        handle_error(exc)