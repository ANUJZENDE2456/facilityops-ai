from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from app.models import Facility
from app.services.security_data import SecurityData
from app.ml.security_anomaly import detect_anomalies


MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "artifacts"
    / "security"
    / "security_anomaly.joblib"
)

SEVERITY_ORDER = {
    "CRITICAL": 4,
    "HIGH": 3,
    "MEDIUM": 2,
    "LOW": 1,
}


@lru_cache(maxsize=1)
def load_security_model():

    return joblib.load(MODEL_PATH)


def utc_datetime(value):

    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


class SecurityAgent:

    def __init__(self, db):

        self.db = db
        self.data = SecurityData(db)

    def create_alert(
        self,
        event_key,
        alert_type,
        severity,
        title,
        description,
        detected_at,
        location=None,
        person_code=None,
        access_event_id=None,
        cctv_event_id=None,
        visitor_log_id=None,
        detection_method="RULE_BASED",
        anomaly_score=None,
        evidence=None,
        recommended_action=None,
    ):

        return {
            "event_key": event_key,
            "alert_type": alert_type,
            "severity": severity,
            "title": title,
            "description": description,
            "detected_at": utc_datetime(
                detected_at
            ).isoformat(),
            "location": location,
            "person_code": person_code,
            "access_event_id": access_event_id,
            "cctv_event_id": cctv_event_id,
            "visitor_log_id": visitor_log_id,
            "detection_method": detection_method,
            "anomaly_score": anomaly_score,
            "evidence": evidence or {},
            "recommended_action": recommended_action,
        }

    def analyze_access_events(self, df):

        if df.empty:
            return [], {
                "status": "NO_DATA",
                "total_anomalies": 0,
            }

        from app.ml.security_anomaly import prepare_features

        ml_summary = {
            "status": "AVAILABLE",
            "algorithm": "Isolation Forest",
            "total_anomalies": 0,
        }

        try:

            artifact = load_security_model()

            prepared = detect_anomalies(
                artifact["model"],
                df,
            )

            ml_summary["total_anomalies"] = int(
                prepared["is_anomaly"].sum()
            )

            ml_summary["model_metrics"] = artifact.get(
                "metrics", {}
            )

        except Exception as exc:

            prepared = prepare_features(df)

            prepared["is_anomaly"] = False
            prepared["anomaly_score"] = 0.0

            ml_summary["status"] = "RULES_ONLY"
            ml_summary["reason"] = type(exc).__name__

        alerts = []
        last_repeated_alert = {}

        for row in prepared.itertuples(index=False):

            event_id = int(row.event_id)
            timestamp = row.recorded_at.to_pydatetime()

            score = (
                round(float(row.anomaly_score), 6)
                if ml_summary["status"] == "AVAILABLE"
                else None
            )

            alert_type = None
            severity = None
            title = None
            description = None
            action = None

            # Rule 1: Unauthorized restricted-area entry.

            if (
                not row.is_authorized
                and row.is_restricted
                and row.access_result == "GRANTED"
                and row.direction == "ENTRY"
            ):

                alert_type = "RESTRICTED_AREA_INTRUSION"
                severity = "CRITICAL"
                title = "Unauthorized restricted-area entry"

                description = (
                    f"{row.person_code} was granted "
                    f"unauthorized entry at "
                    f"{row.access_point_name}."
                )

                action = (
                    "Notify security personnel and "
                    "verify access-control permissions."
                )

            # Rule 2: Other unauthorized access attempts.

            elif not row.is_authorized:

                alert_type = "UNAUTHORIZED_ACCESS"
                severity = "HIGH"
                title = "Unauthorized access event"

                description = (
                    f"Unauthorized access by "
                    f"{row.person_code} at "
                    f"{row.access_point_name}. "
                    f"Result: {row.access_result}."
                )

                action = (
                    "Review credentials, access logs "
                    "and authorization records."
                )

            # Rule 3: Unusual employee access hours.

            elif (
                row.is_employee
                and row.is_after_hours
                and row.is_entry
            ):

                alert_type = "AFTER_HOURS_ACCESS"
                severity = "MEDIUM"
                title = "Unusual after-hours access"

                description = (
                    f"{row.person_code} entered "
                    f"{row.access_point_name} "
                    f"outside standard access hours."
                )

                action = (
                    "Verify the employee's approved "
                    "working schedule."
                )

            # Rule 4: ML-only anomalies.

            elif row.is_anomaly:

                alert_type = "ABNORMAL_ACCESS_PATTERN"
                severity = "MEDIUM"
                title = "Unusual access behavior"

                description = (
                    "Isolation Forest detected an "
                    f"unusual access pattern involving "
                    f"{row.person_code}."
                )

                action = (
                    "Review historical access behavior "
                    "before confirming an incident."
                )

            if alert_type:

                detection_method = (
                    "ML"
                    if alert_type == "ABNORMAL_ACCESS_PATTERN"
                    else (
                        "HYBRID"
                        if row.is_anomaly
                        else "RULE_BASED"
                    )
                )

                alerts.append(
                    self.create_alert(
                        event_key=(
                            f"ACCESS:{event_id}:{alert_type}"
                        ),
                        alert_type=alert_type,
                        severity=severity,
                        title=title,
                        description=description,
                        detected_at=timestamp,
                        location=row.access_point_name,
                        person_code=row.person_code,
                        access_event_id=event_id,
                        detection_method=detection_method,
                        anomaly_score=score,
                        evidence={
                            "access_result": row.access_result,
                            "access_method": row.access_method,
                            "direction": row.direction,
                            "is_authorized": bool(
                                row.is_authorized
                            ),
                            "is_restricted": bool(
                                row.is_restricted
                            ),
                            "ml_anomaly": bool(
                                row.is_anomaly
                            ),
                        },
                        recommended_action=action,
                    )
                )

            # Rule 5: Repeated denied attempts.
            # Avoid generating a burst alert for every attempt.

            if (
                row.access_result == "DENIED"
                and row.denials_last_5min >= 3
            ):

                person = row.person_code

                previous = last_repeated_alert.get(
                    person
                )

                if (
                    previous is not None
                    and (
                        timestamp - previous
                    ).total_seconds() <= 300
                ):
                    continue

                last_repeated_alert[person] = timestamp

                alerts.append(
                    self.create_alert(
                        event_key=(
                            f"ACCESS:{event_id}:"
                            "REPEATED_ACCESS_DENIAL"
                        ),
                        alert_type="REPEATED_ACCESS_DENIAL",
                        severity="HIGH",
                        title="Repeated access denials",
                        description=(
                            f"{person} recorded "
                            f"{row.denials_last_5min} "
                            "denied attempts within "
                            "five minutes."
                        ),
                        detected_at=timestamp,
                        location=row.access_point_name,
                        person_code=person,
                        access_event_id=event_id,
                        anomaly_score=score,
                        evidence={
                            "denials_last_5min": int(
                                row.denials_last_5min
                            ),
                            "attempts_last_5min": int(
                                row.attempts_last_5min
                            ),
                        },
                        recommended_action=(
                            "Investigate repeated access "
                            "failures and verify credentials."
                        ),
                    )
                )

        return alerts, ml_summary

    def analyze_cctv_events(self, events):

        alerts = []

        for event in events:

            if not event.is_suspicious:
                continue

            if event.event_type == "CAMERA_TAMPERING":

                alert_type = "CAMERA_TAMPERING"

            elif (
                event.event_type
                == "RESTRICTED_AREA_INTRUSION"
            ):

                alert_type = "RESTRICTED_AREA_INTRUSION"

            else:

                alert_type = "SUSPICIOUS_CCTV_ACTIVITY"

            alerts.append(
                self.create_alert(
                    event_key=(
                        f"CCTV:{event.id}:{alert_type}"
                    ),
                    alert_type=alert_type,
                    severity=event.severity,
                    title=event.event_type.replace(
                        "_", " "
                    ).title(),
                    description=(
                        f"Reported {event.event_type} "
                        f"event at {event.location}."
                    ),
                    detected_at=event.recorded_at,
                    location=event.location,
                    cctv_event_id=event.id,
                    evidence={
                        "camera_code": event.camera_code,
                        "event_type": event.event_type,
                        "confidence": float(
                            event.confidence
                        ),
                        "person_count": event.person_count,
                        "duration_seconds": (
                            event.duration_seconds
                        ),
                        "source": event.source,
                    },
                    recommended_action=(
                        "Review the reported CCTV event "
                        "and verify the incident."
                    ),
                )
            )

        return alerts

    def analyze_visitor_logs(self, visitors):

        alerts = []
        now = datetime.now(timezone.utc)

        for visitor in visitors:

            expected = utc_datetime(
                visitor.expected_checkout_at
            )

            actual = (
                utc_datetime(visitor.check_out_at)
                if visitor.check_out_at
                else now
            )

            overstay_minutes = max(
                0,
                (actual - expected).total_seconds() / 60,
            )

            if overstay_minutes <= 0:
                continue

            location = (
                visitor.authorized_space.space_name
                if visitor.authorized_space
                else "Facility"
            )

            alerts.append(
                self.create_alert(
                    event_key=(
                        f"VISITOR:{visitor.id}:OVERSTAY"
                    ),
                    alert_type="VISITOR_OVERSTAY",
                    severity="MEDIUM",
                    title="Visitor exceeded authorized duration",
                    description=(
                        f"{visitor.visitor_code} exceeded "
                        f"the expected checkout time by "
                        f"{overstay_minutes:.0f} minutes."
                    ),
                    detected_at=expected,
                    location=location,
                    person_code=visitor.visitor_code,
                    visitor_log_id=visitor.id,
                    evidence={
                        "visitor_type": visitor.visitor_type,
                        "pass_status": visitor.pass_status,
                        "visit_status": visitor.visit_status,
                        "overstay_minutes": round(
                            overstay_minutes, 2
                        ),
                        "still_checked_in": (
                            visitor.check_out_at is None
                        ),
                        "expected_checkout_at": (
                            expected.isoformat()
                        ),
                    },
                    recommended_action=(
                        "Verify checkout records and "
                        "contact the visitor's host "
                        "if the visit is still active."
                    ),
                )
            )

        return alerts

    def analyze_facility(self, facility_id, days=30):

        facility = self.db.get(
            Facility,
            facility_id,
        )

        if not facility:
            return {"error": "Facility not found"}

        now = datetime.now(timezone.utc)

        since = now - timedelta(days=days)

        access_points = self.data.load_access_points(
            facility_id
        )

        # Include five minutes of earlier history
        # for rolling access-attempt features.

        access_df = self.data.load_access_events(
            facility_id,
            since=since - timedelta(minutes=5),
        )

        cctv_events = self.data.load_cctv_events(
            facility_id,
            since=since,
        )

        visitors = self.data.load_visitor_logs(
            facility_id,
            since=since,
        )

        access_alerts, ml_summary = (
            self.analyze_access_events(access_df)
        )

        cctv_alerts = self.analyze_cctv_events(
            cctv_events
        )

        visitor_alerts = self.analyze_visitor_logs(
            visitors
        )

        alerts = (
            access_alerts
            + cctv_alerts
            + visitor_alerts
        )

        alerts = [
            alert
            for alert in alerts
            if datetime.fromisoformat(
                alert["detected_at"]
            ) >= since
        ]

        alerts.sort(
            key=lambda alert: (
                SEVERITY_ORDER.get(
                    alert["severity"], 0
                ),
                alert["detected_at"],
            ),
            reverse=True,
        )

        if not access_df.empty:

            access_df = access_df[
                pd.to_datetime(
                    access_df["recorded_at"],
                    utc=True,
                ) >= since
            ]

        total_access_events = len(access_df)

        denied_events = (
            int(
                (
                    access_df["access_result"]
                    == "DENIED"
                ).sum()
            )
            if not access_df.empty
            else 0
        )

        unauthorized_events = (
            int(
                (
                    access_df["is_authorized"]
                    == False
                ).sum()
            )
            if not access_df.empty
            else 0
        )

        severity_summary = {
            severity: sum(
                alert["severity"] == severity
                for alert in alerts
            )
            for severity in SEVERITY_ORDER
        }

        return {
            "facility_id": facility.id,
            "facility_name": facility.name,
            "period_days": days,
            "period_start": since.isoformat(),
            "analyzed_at": now.isoformat(),
            "total_access_points": len(access_points),
            "restricted_access_points": sum(
                point.is_restricted
                for point in access_points
            ),
            "total_access_events": total_access_events,
            "denied_access_events": denied_events,
            "unauthorized_access_events": (
                unauthorized_events
            ),
            "total_cctv_events": len(cctv_events),
            "suspicious_cctv_events": sum(
                event.is_suspicious
                for event in cctv_events
            ),
            "total_visitors": len(visitors),
            "active_visitors": sum(
                visitor.check_out_at is None
                for visitor in visitors
            ),
            "total_alerts": len(alerts),
            "severity_summary": severity_summary,
            "ml_summary": ml_summary,
            "alerts": alerts,
        }