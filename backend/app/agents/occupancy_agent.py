from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.models import Facility, Space, OccupancyReading


class OccupancyAgent:

    def __init__(self, db):
        self.db = db

    def analyze_space(self, space_id: int):

        space = self.db.get(Space, space_id)

        if not space:
            return {"error": "Space not found"}

        latest = self.db.scalar(
            select(OccupancyReading)
            .where(OccupancyReading.space_id == space_id)
            .order_by(OccupancyReading.recorded_at.desc())
            .limit(1)
        )

        if not latest:
            return {"error": "No occupancy data available"}

        utilization = round(
            latest.occupancy_count / space.capacity * 100,
            2,
        )

        timestamp = latest.recorded_at

        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)

        age_hours = (
            datetime.now(timezone.utc) - timestamp
        ).total_seconds() / 3600

        local_time = timestamp.astimezone(
            ZoneInfo("Asia/Kolkata")
        )

        business_hours = (
            local_time.weekday() < 5
            and 9 <= local_time.hour < 18
        )

        if age_hours > 2:
            status = "STALE_TELEMETRY"
            severity = "MEDIUM"
            recommendation = "Check occupancy sensor connectivity."

        elif utilization > 100:
            status = "OVERCROWDED"
            severity = "HIGH"
            recommendation = "Redirect occupants to available spaces."

        elif utilization >= 85:
            status = "NEAR_CAPACITY"
            severity = "MEDIUM"
            recommendation = "Monitor occupancy and available capacity."

        elif utilization < 30 and business_hours:
            status = "LOW_UTILIZATION"
            severity = "LOW"
            recommendation = "Review workspace allocation."

        else:
            status = "NORMAL"
            severity = "NONE"
            recommendation = "Continue monitoring."

        return {
            "space_id": space.id,
            "space_code": space.space_code,
            "space_name": space.space_name,
            "space_type": space.space_type,
            "floor": space.floor,
            "capacity": space.capacity,
            "current_occupancy": latest.occupancy_count,
            "utilization_percent": utilization,
            "available_capacity": max(
                0, space.capacity - latest.occupancy_count
            ),
            "status": status,
            "severity": severity,
            "recommendation": recommendation,
            "recorded_at": timestamp.isoformat(),
            "telemetry_age_hours": round(age_hours, 2),
        }

    def analyze_facility(self, facility_id: int):

        facility = self.db.get(Facility, facility_id)

        if not facility:
            return {"error": "Facility not found"}

        spaces = self.db.scalars(
            select(Space)
            .where(Space.facility_id == facility_id)
            .where(Space.status == "ACTIVE")
            .order_by(Space.id)
        ).all()

        results = []
        alerts = []

        for space in spaces:

            result = self.analyze_space(space.id)

            if "error" in result:
                continue

            results.append(result)

            if result["severity"] != "NONE":
                alerts.append({
                    "space_id": result["space_id"],
                    "space_code": result["space_code"],
                    "space_name": result["space_name"],
                    "alert_type": result["status"],
                    "severity": result["severity"],
                    "message": result["recommendation"],
                    "occupancy_count": result["current_occupancy"],
                    "capacity": result["capacity"],
                    "recorded_at": result["recorded_at"],
                })

        total_capacity = sum(
            s["capacity"] for s in results
        )

        total_occupancy = sum(
            s["current_occupancy"] for s in results
        )

        utilization = (
            round(total_occupancy / total_capacity * 100, 2)
            if total_capacity else 0
        )

        return {
            "facility_id": facility_id,
            "facility_name": facility.name,
            "total_spaces": len(spaces),
            "analyzed_spaces": len(results),
            "total_capacity": total_capacity,
            "total_occupancy": total_occupancy,
            "utilization_percent": utilization,
            "overcrowded_spaces": sum(
                s["status"] == "OVERCROWDED"
                for s in results
            ),
            "low_utilization_spaces": sum(
                s["status"] == "LOW_UTILIZATION"
                for s in results
            ),
            "total_alerts": len(alerts),
            "spaces": results,
            "alerts": alerts,
        }