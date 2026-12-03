from collections import Counter
from datetime import datetime, timedelta, timezone

import pandas as pd

from app.models import Facility
from app.services.security_data import SecurityData
from app.agents.security_agent import utc_datetime


class SecurityAnalytics:

    def __init__(self, db):

        self.db = db
        self.data = SecurityData(db)

    def access_analytics(self, facility_id, days=30):

        facility = self.db.get(Facility, facility_id)

        if not facility:
            return {"error": "Facility not found"}

        since = datetime.now(timezone.utc) - timedelta(
            days=days
        )

        df = self.data.load_access_events(
            facility_id,
            since=since,
        )

        result = {
            "facility_id": facility_id,
            "facility_name": facility.name,
            "period_days": days,
            "total_events": 0,
            "granted_events": 0,
            "denied_events": 0,
            "unauthorized_events": 0,
            "denial_rate": 0,
            "daily_trends": [],
            "hourly_distribution": [],
            "access_points": [],
            "person_type_distribution": {},
            "access_method_distribution": {},
            "denial_reasons": {},
        }

        if df.empty:
            return result

        local_time = pd.to_datetime(
            df["recorded_at"],
            utc=True,
        ).dt.tz_convert("Asia/Kolkata")

        df["date"] = local_time.dt.strftime("%Y-%m-%d")
        df["hour"] = local_time.dt.hour

        df["denied"] = (
            df["access_result"] == "DENIED"
        ).astype(int)

        df["granted"] = (
            df["access_result"] == "GRANTED"
        ).astype(int)

        df["unauthorized"] = (
            ~df["is_authorized"].astype(bool)
        ).astype(int)

        result.update({
            "total_events": len(df),
            "granted_events": int(df["granted"].sum()),
            "denied_events": int(df["denied"].sum()),
            "unauthorized_events": int(
                df["unauthorized"].sum()
            ),
            "denial_rate": round(
                df["denied"].mean() * 100,
                2,
            ),
        })

        for date, group in df.groupby("date"):

            result["daily_trends"].append({
                "date": date,
                "total_events": len(group),
                "granted": int(group["granted"].sum()),
                "denied": int(group["denied"].sum()),
                "unauthorized": int(
                    group["unauthorized"].sum()
                ),
            })

        for hour in range(24):

            group = df[df["hour"] == hour]

            result["hourly_distribution"].append({
                "hour": hour,
                "total_events": len(group),
                "denied": int(group["denied"].sum()),
                "unauthorized": int(
                    group["unauthorized"].sum()
                ),
            })

        for point in self.data.load_access_points(
            facility_id
        ):

            group = df[
                df["access_point_id"] == point.id
            ]

            result["access_points"].append({
                "access_point_id": point.id,
                "access_point_code": point.access_point_code,
                "access_point_name": point.access_point_name,
                "is_restricted": point.is_restricted,
                "floor": point.floor,
                "total_events": len(group),
                "granted": int(group["granted"].sum()),
                "denied": int(group["denied"].sum()),
                "unauthorized": int(
                    group["unauthorized"].sum()
                ),
                "denial_rate": round(
                    group["denied"].mean() * 100,
                    2,
                ) if not group.empty else 0,
            })

        result["access_points"].sort(
            key=lambda item: item["unauthorized"],
            reverse=True,
        )

        result["person_type_distribution"] = {
            str(key): int(value)
            for key, value in
            df["person_type"].value_counts().items()
        }

        result["access_method_distribution"] = {
            str(key): int(value)
            for key, value in
            df["access_method"].value_counts().items()
        }

        result["denial_reasons"] = {
            str(key): int(value)
            for key, value in
            df.loc[
                df["denied"] == 1,
                "denial_reason",
            ].fillna("UNSPECIFIED").value_counts().items()
        }

        return result

    def cctv_analytics(self, facility_id, days=30):

        facility = self.db.get(Facility, facility_id)

        if not facility:
            return {"error": "Facility not found"}

        since = datetime.now(timezone.utc) - timedelta(
            days=days
        )

        events = self.data.load_cctv_events(
            facility_id,
            since=since,
        )

        suspicious = [
            event
            for event in events
            if event.is_suspicious
        ]

        event_types = Counter(
            event.event_type
            for event in suspicious
        )

        severity = Counter(
            event.severity
            for event in suspicious
        )

        camera_stats = {}

        for event in events:

            camera = camera_stats.setdefault(
                event.camera_code,
                {
                    "camera_code": event.camera_code,
                    "location": event.location,
                    "total_events": 0,
                    "suspicious_events": 0,
                    "critical_events": 0,
                },
            )

            camera["total_events"] += 1

            if event.is_suspicious:

                camera["suspicious_events"] += 1

                if event.severity == "CRITICAL":
                    camera["critical_events"] += 1

        return {
            "facility_id": facility_id,
            "facility_name": facility.name,
            "period_days": days,
            "total_events": len(events),
            "suspicious_events": len(suspicious),
            "normal_events": len(events) - len(suspicious),
            "suspicious_event_rate": round(
                len(suspicious) / len(events) * 100,
                2,
            ) if events else 0,
            "event_type_distribution": dict(event_types),
            "severity_distribution": dict(severity),
            "camera_analytics": sorted(
                camera_stats.values(),
                key=lambda item: item["suspicious_events"],
                reverse=True,
            ),
            "recent_suspicious_events": [
                {
                    "event_id": event.id,
                    "camera_code": event.camera_code,
                    "location": event.location,
                    "event_type": event.event_type,
                    "severity": event.severity,
                    "confidence": float(event.confidence),
                    "person_count": event.person_count,
                    "duration_seconds": event.duration_seconds,
                    "description": event.description,
                    "recorded_at": event.recorded_at.isoformat(),
                    "source": event.source,
                }
                for event in suspicious[:100]
            ],
        }

    def visitor_analytics(self, facility_id, days=30):

        facility = self.db.get(Facility, facility_id)

        if not facility:
            return {"error": "Facility not found"}

        now = datetime.now(timezone.utc)
        since = now - timedelta(days=days)

        visitors = self.data.load_visitor_logs(
            facility_id,
            since=since,
        )

        active = 0
        checked_out = 0
        overstayed = 0
        active_overstays = 0

        completed_durations = []
        visitor_records = []

        for visitor in visitors:

            check_in = utc_datetime(
                visitor.check_in_at
            )

            expected = utc_datetime(
                visitor.expected_checkout_at
            )

            check_out = (
                utc_datetime(visitor.check_out_at)
                if visitor.check_out_at
                else None
            )

            end_time = check_out or now

            duration = max(
                0,
                (end_time - check_in).total_seconds() / 60,
            )

            overstay = max(
                0,
                (end_time - expected).total_seconds() / 60,
            )

            if check_out:

                checked_out += 1
                completed_durations.append(duration)

            else:

                active += 1

            if overstay > 0:

                overstayed += 1

                if not check_out:
                    active_overstays += 1

            current_status = (
                "CHECKED_OUT"
                if check_out
                else (
                    "OVERSTAYED"
                    if overstay > 0
                    else "CHECKED_IN"
                )
            )

            visitor_records.append({
                "visitor_log_id": visitor.id,
                "visitor_code": visitor.visitor_code,
                "visitor_type": visitor.visitor_type,
                "host_code": visitor.host_code,
                "purpose": visitor.purpose,
                "authorized_space": (
                    visitor.authorized_space.space_name
                    if visitor.authorized_space
                    else None
                ),
                "check_in_at": check_in.isoformat(),
                "expected_checkout_at": expected.isoformat(),
                "check_out_at": (
                    check_out.isoformat()
                    if check_out
                    else None
                ),
                "pass_status": visitor.pass_status,
                "visit_status": current_status,
                "duration_minutes": round(duration, 2),
                "overstay_minutes": round(overstay, 2),
                "is_overstayed": overstay > 0,
            })

        return {
            "facility_id": facility_id,
            "facility_name": facility.name,
            "period_days": days,
            "total_visitors": len(visitors),
            "active_visitors": active,
            "checked_out_visitors": checked_out,
            "overstayed_visitors": overstayed,
            "active_overstays": active_overstays,
            "average_visit_duration_minutes": round(
                sum(completed_durations)
                / len(completed_durations),
                2,
            ) if completed_durations else 0,
            "visitor_type_distribution": dict(
                Counter(
                    visitor.visitor_type
                    for visitor in visitors
                )
            ),
            "visitors": visitor_records,
        }

    def visitor_movement(self, facility_id, visitor_code):

        facility = self.db.get(Facility, facility_id)

        if not facility:
            return {"error": "Facility not found"}

        df = self.data.load_access_events(facility_id)

        if df.empty:
            return {"error": "Visitor movement not found"}

        events = df[
            (df["person_code"] == visitor_code)
            & (df["person_type"] == "VISITOR")
        ]

        if events.empty:
            return {"error": "Visitor movement not found"}

        timeline = []

        for event in events.itertuples(index=False):

            timeline.append({
                "event_id": int(event.event_id),
                "access_point_code": event.access_point_code,
                "location": event.access_point_name,
                "direction": event.direction,
                "access_result": event.access_result,
                "access_method": event.access_method,
                "is_authorized": bool(event.is_authorized),
                "recorded_at": utc_datetime(
                    event.recorded_at
                ).isoformat(),
            })

        return {
            "facility_id": facility_id,
            "visitor_code": visitor_code,
            "total_movements": len(timeline),
            "last_recorded_location": timeline[-1]["location"],
            "timeline": timeline,
        }