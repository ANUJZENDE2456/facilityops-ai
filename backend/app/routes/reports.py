import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Facility
from app.services.report_service import ReportService


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/reports",
    tags=["Facility Intelligence Reports"],
)


@router.get("/campus/pdf")
def campus_report(
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
):

    try:

        buffer = ReportService(db).generate(days=days)

        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    f'attachment; filename="campus_report_{days}d.pdf"'
            },
        )

    except Exception as exc:

        logger.exception("Campus report generation failed")

        raise HTTPException(
            status_code=500,
            detail="Campus report generation failed",
        ) from exc


@router.get("/facilities/{facility_id}/pdf")
def facility_report(
    facility_id: int,
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
):

    if db.get(Facility, facility_id) is None:

        raise HTTPException(
            status_code=404,
            detail="Facility not found",
        )

    try:

        buffer = ReportService(db).generate(
            facility_id=facility_id,
            days=days,
        )

        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    f'attachment; filename="facility_{facility_id}_{days}d.pdf"'
            },
        )

    except Exception as exc:

        logger.exception("Facility report generation failed")

        raise HTTPException(
            status_code=500,
            detail="Facility report generation failed",
        ) from exc