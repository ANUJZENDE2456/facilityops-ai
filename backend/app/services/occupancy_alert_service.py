from datetime import datetime, timezone

from sqlalchemy import select

from app.models import (
    Space,
    OccupancyReading,
    OccupancyAlert,
)


class OccupancyAlertService:

    def __init__(self, db):
        self.db = db

    def generate_alerts(self, facility_id: int):

        rows = self.db.execute(
            select(OccupancyReading, Space)
            .join(
                Space,
                Space.id == OccupancyReading.space_id,
            )
            .where(Space.facility_id == facility_id)
            .where(
                OccupancyReading.occupancy_count
                > Space.capacity
            )
            .order_by(OccupancyReading.recorded_at)
        ).all()

        existing = self.db.execute(
            select(
                OccupancyAlert.space_id,
                OccupancyAlert.created_at,
                OccupancyAlert.alert_type,
            )
            .join(
                Space,
                Space.id == OccupancyAlert.space_id,
            )
            .where(Space.facility_id == facility_id)
        ).all()

        existing_keys = {
            (row[0], row[1], row[2])
            for row in existing
        }

        created = 0

        for reading, space in rows:

            key = (
                space.id,
                reading.recorded_at,
                "OVERCROWDING",
            )

            if key in existing_keys:
                continue

            utilization = round(
                reading.occupancy_count
                / space.capacity * 100,
                2,
            )

            alert = OccupancyAlert(
                space_id=space.id,
                alert_type="OVERCROWDING",
                severity=(
                    "CRITICAL"
                    if utilization >= 125
                    else "HIGH"
                ),
                message=(
                    f"{space.space_name} recorded "
                    f"{reading.occupancy_count} occupants "
                    f"against a capacity of {space.capacity}. "
                    f"Utilization: {utilization}%."
                ),
                occupancy_count=reading.occupancy_count,
                capacity=space.capacity,
                status="OPEN",
                created_at=reading.recorded_at,
            )

            self.db.add(alert)
            existing_keys.add(key)
            created += 1

        self.db.commit()

        return {
            "facility_id": facility_id,
            "overcrowding_readings": len(rows),
            "new_alerts_created": created,
        }

    def get_alerts(self, facility_id: int):

        rows = self.db.execute(
            select(OccupancyAlert, Space)
            .join(
                Space,
                Space.id == OccupancyAlert.space_id,
            )
            .where(Space.facility_id == facility_id)
            .order_by(
                OccupancyAlert.created_at.desc()
            )
        ).all()

        alerts = []

        for alert, space in rows:

            alerts.append({
                "alert_id": alert.id,
                "space_id": space.id,
                "space_code": space.space_code,
                "space_name": space.space_name,
                "alert_type": alert.alert_type,
                "severity": alert.severity,
                "message": alert.message,
                "occupancy_count": alert.occupancy_count,
                "capacity": alert.capacity,
                "status": alert.status,
                "created_at": alert.created_at.isoformat(),
                "resolved_at": (
                    alert.resolved_at.isoformat()
                    if alert.resolved_at else None
                ),
            })

        return {
            "facility_id": facility_id,
            "total_alerts": len(alerts),
            "open_alerts": sum(
                a["status"] == "OPEN"
                for a in alerts
            ),
            "resolved_alerts": sum(
                a["status"] == "RESOLVED"
                for a in alerts
            ),
            "alerts": alerts,
        }

    def resolve_alert(self, alert_id: int):

        alert = self.db.get(
            OccupancyAlert, alert_id
        )

        if not alert:
            return {"error": "Alert not found"}

        if alert.status != "RESOLVED":
            alert.status = "RESOLVED"
            alert.resolved_at = datetime.now(
                timezone.utc
            )

            self.db.commit()

        return {
            "alert_id": alert.id,
            "status": alert.status,
            "resolved_at": alert.resolved_at.isoformat(),
        }