import pandas as pd

from sqlalchemy import select

from app.models import (
    AccessEvent,
    AccessPoint,
    CCTVEvent,
    VisitorLog,
)


class SecurityData:

    def __init__(self, db):
        self.db = db

    def load_access_events(
        self,
        facility_id,
        since=None,
    ):

        statement = (
            select(
                AccessEvent.id.label("event_id"),
                AccessPoint.facility_id,
                AccessEvent.access_point_id,
                AccessPoint.access_point_code,
                AccessPoint.access_point_name,
                AccessPoint.is_restricted,
                AccessEvent.person_code,
                AccessEvent.person_type,
                AccessEvent.access_method,
                AccessEvent.direction,
                AccessEvent.access_result,
                AccessEvent.denial_reason,
                AccessEvent.is_authorized,
                AccessEvent.recorded_at,
            )
            .join(
                AccessPoint,
                AccessEvent.access_point_id
                == AccessPoint.id,
            )
            .where(
                AccessPoint.facility_id
                == facility_id
            )
        )

        if since is not None:

            statement = statement.where(
                AccessEvent.recorded_at >= since
            )

        statement = statement.order_by(
            AccessEvent.recorded_at,
            AccessEvent.id,
        )

        rows = self.db.execute(
            statement
        ).mappings().all()

        return pd.DataFrame(
            [dict(row) for row in rows]
        )

    def load_cctv_events(
        self,
        facility_id,
        since=None,
    ):

        statement = select(CCTVEvent).where(
            CCTVEvent.facility_id == facility_id
        )

        if since is not None:

            statement = statement.where(
                CCTVEvent.recorded_at >= since
            )

        statement = statement.order_by(
            CCTVEvent.recorded_at.desc()
        )

        return self.db.scalars(statement).all()

    def load_visitor_logs(
        self,
        facility_id,
        since=None,
    ):

        statement = select(VisitorLog).where(
            VisitorLog.facility_id == facility_id
        )

        if since is not None:

            statement = statement.where(
                VisitorLog.check_in_at >= since
            )

        statement = statement.order_by(
            VisitorLog.check_in_at.desc()
        )

        return self.db.scalars(statement).all()

    def load_access_points(self, facility_id):

        statement = (
            select(AccessPoint)
            .where(
                AccessPoint.facility_id
                == facility_id
            )
            .order_by(
                AccessPoint.access_point_code
            )
        )

        return self.db.scalars(statement).all()