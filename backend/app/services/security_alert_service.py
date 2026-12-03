from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.models import Facility, SecurityAlert
from app.agents.security_agent import SecurityAgent


VALID_STATUSES = {
    "OPEN",
    "INVESTIGATING",
    "RESOLVED",
    "FALSE_POSITIVE",
}


STATUS_TRANSITIONS = {
    "OPEN": {
        "INVESTIGATING",
        "RESOLVED",
        "FALSE_POSITIVE",
    },
    "INVESTIGATING": {
        "RESOLVED",
        "FALSE_POSITIVE",
    },
    "RESOLVED": set(),
    "FALSE_POSITIVE": set(),
}


class SecurityAlertService:

    def __init__(self, db):

        self.db = db
        self.agent = SecurityAgent(db)

    def generate_alerts(self, facility_id, days=90):

        analysis = self.agent.analyze_facility(
            facility_id,
            days=days,
        )

        if "error" in analysis:
            return analysis

        candidates = analysis["alerts"]

        created = 0

        try:

            for alert in candidates:

                values = {
                    "facility_id": facility_id,
                    "event_key": alert["event_key"],
                    "alert_type": alert["alert_type"],
                    "severity": alert["severity"],
                    "title": alert["title"],
                    "description": alert["description"],
                    "location": alert["location"],
                    "person_code": alert["person_code"],
                    "access_event_id": alert["access_event_id"],
                    "cctv_event_id": alert["cctv_event_id"],
                    "visitor_log_id": alert["visitor_log_id"],
                    "detection_method": alert["detection_method"],
                    "anomaly_score": alert["anomaly_score"],
                    "evidence": alert["evidence"],
                    "recommended_action": alert["recommended_action"],
                    "status": "OPEN",
                    "detected_at": datetime.fromisoformat(
                        alert["detected_at"]
                    ),
                }

                statement = (
                    insert(SecurityAlert)
                    .values(**values)
                    .on_conflict_do_nothing(
                        index_elements=[
                            "facility_id",
                            "event_key",
                        ]
                    )
                    .returning(SecurityAlert.id)
                )

                inserted_id = self.db.execute(
                    statement
                ).scalar_one_or_none()

                if inserted_id is not None:
                    created += 1

            self.db.commit()

        except Exception:

            self.db.rollback()
            raise

        return {
            "facility_id": facility_id,
            "facility_name": analysis["facility_name"],
            "period_days": days,
            "detected_alerts": len(candidates),
            "created_alerts": created,
            "duplicate_alerts_skipped": (
                len(candidates) - created
            ),
            "ml_status": analysis["ml_summary"]["status"],
        }

    def serialize_alert(self, alert):

        return {
            "alert_id": alert.id,
            "facility_id": alert.facility_id,
            "event_key": alert.event_key,
            "alert_type": alert.alert_type,
            "severity": alert.severity,
            "title": alert.title,
            "description": alert.description,
            "location": alert.location,
            "person_code": alert.person_code,
            "access_event_id": alert.access_event_id,
            "cctv_event_id": alert.cctv_event_id,
            "visitor_log_id": alert.visitor_log_id,
            "detection_method": alert.detection_method,
            "anomaly_score": alert.anomaly_score,
            "evidence": alert.evidence,
            "recommended_action": alert.recommended_action,
            "status": alert.status,
            "investigation_notes": alert.investigation_notes,
            "detected_at": (
                alert.detected_at.isoformat()
            ),
            "created_at": (
                alert.created_at.isoformat()
            ),
            "resolved_at": (
                alert.resolved_at.isoformat()
                if alert.resolved_at
                else None
            ),
        }

    def get_alerts(
        self,
        facility_id,
        status=None,
        severity=None,
        alert_type=None,
    ):

        facility = self.db.get(
            Facility,
            facility_id,
        )

        if not facility:
            return {"error": "Facility not found"}

        statement = (
            select(SecurityAlert)
            .where(
                SecurityAlert.facility_id == facility_id
            )
            .order_by(
                SecurityAlert.detected_at.desc(),
                SecurityAlert.id.desc(),
            )
        )

        all_alerts = self.db.scalars(
            statement
        ).all()

        filtered_alerts = [
            alert
            for alert in all_alerts
            if (
                status is None
                or alert.status == status
            )
            and (
                severity is None
                or alert.severity == severity
            )
            and (
                alert_type is None
                or alert.alert_type == alert_type
            )
        ]

        return {
            "facility_id": facility_id,
            "facility_name": facility.name,
            "total_alerts": len(all_alerts),
            "filtered_alerts": len(filtered_alerts),
            "open_alerts": sum(
                alert.status == "OPEN"
                for alert in all_alerts
            ),
            "investigating_alerts": sum(
                alert.status == "INVESTIGATING"
                for alert in all_alerts
            ),
            "resolved_alerts": sum(
                alert.status == "RESOLVED"
                for alert in all_alerts
            ),
            "false_positive_alerts": sum(
                alert.status == "FALSE_POSITIVE"
                for alert in all_alerts
            ),
            "severity_summary": {
                severity: sum(
                    alert.severity == severity
                    for alert in all_alerts
                )
                for severity in [
                    "CRITICAL",
                    "HIGH",
                    "MEDIUM",
                    "LOW",
                ]
            },
            "alerts": [
                self.serialize_alert(alert)
                for alert in filtered_alerts
            ],
        }

    def get_alert(self, alert_id):

        alert = self.db.get(
            SecurityAlert,
            alert_id,
        )

        if not alert:
            return {"error": "Security alert not found"}

        return self.serialize_alert(alert)

    def update_status(
        self,
        alert_id,
        status,
        investigation_notes=None,
    ):

        status = status.strip().upper()

        if status not in VALID_STATUSES:
            return {"error": "Invalid security alert status"}

        statement = (
            select(SecurityAlert)
            .where(SecurityAlert.id == alert_id)
            .with_for_update()
        )

        try:

            alert = self.db.scalar(statement)

            if not alert:

                self.db.rollback()

                return {
                    "error": "Security alert not found"
                }

            current_status = alert.status

            if (
                status != current_status
                and status not in STATUS_TRANSITIONS.get(
                    current_status,
                    set(),
                )
            ):

                self.db.rollback()

                return {
                    "error": (
                        f"Cannot transition from "
                        f"{current_status} to {status}"
                    )
                }

            notes = (
                investigation_notes.strip()
                if investigation_notes
                else ""
            )

            if (
                status != current_status
                and status in {
                    "RESOLVED",
                    "FALSE_POSITIVE",
                }
                and not notes
            ):

                self.db.rollback()

                return {
                    "error": (
                        "Investigation notes are required "
                        "when closing an alert"
                    )
                }

            now = datetime.now(timezone.utc)

            if notes:

                entry = (
                    f"[{now.isoformat()}] "
                    f"{current_status} -> {status}\n"
                    f"{notes}"
                )

                alert.investigation_notes = (
                    f"{alert.investigation_notes}\n\n{entry}"
                    if alert.investigation_notes
                    else entry
                )

            alert.status = status

            if (
                status != current_status
                and status in {
                    "RESOLVED",
                    "FALSE_POSITIVE",
                }
            ):

                alert.resolved_at = now

            self.db.commit()
            self.db.refresh(alert)

            return self.serialize_alert(alert)

        except Exception:

            self.db.rollback()
            raise