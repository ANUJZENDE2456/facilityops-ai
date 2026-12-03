import pandas as pd

from sqlalchemy import select

from app.models import Space, OccupancyReading


class OccupancyAnalytics:

    def __init__(self, db):
        self.db = db

    def load_data(self, facility_id: int, days: int = 30):

        rows = self.db.execute(
            select(
                Space.id,
                Space.space_code,
                Space.space_name,
                Space.space_type,
                Space.floor,
                Space.capacity,
                OccupancyReading.recorded_at,
                OccupancyReading.occupancy_count,
            )
            .join(
                OccupancyReading,
                OccupancyReading.space_id == Space.id,
            )
            .where(Space.facility_id == facility_id)
            .where(Space.status == "ACTIVE")
        ).all()

        df = pd.DataFrame(
            rows,
            columns=[
                "space_id",
                "space_code",
                "space_name",
                "space_type",
                "floor",
                "capacity",
                "recorded_at",
                "occupancy_count",
            ],
        )

        if df.empty:
            return df

        df["recorded_at"] = pd.to_datetime(
            df["recorded_at"], utc=True
        )

        latest = df["recorded_at"].max()

        cutoff = latest - pd.Timedelta(days=days)

        df = df[df["recorded_at"] > cutoff].copy()

        local_time = df["recorded_at"].dt.tz_convert(
            "Asia/Kolkata"
        )

        df["hour"] = local_time.dt.hour
        df["day_of_week"] = local_time.dt.dayofweek

        df["utilization"] = (
            df["occupancy_count"] / df["capacity"] * 100
        )

        df["overcrowded"] = (
            df["occupancy_count"] > df["capacity"]
        )

        return df

    def utilization_summary(
        self, facility_id: int, days: int = 30
    ):

        df = self.load_data(facility_id, days)

        if df.empty:
            return {"error": "No occupancy data available"}

        business = df[
            (df["day_of_week"] < 5)
            & (df["hour"] >= 9)
            & (df["hour"] < 18)
        ]

        spaces = []

        for space_id, group in df.groupby("space_id"):

            info = group.iloc[0]

            working = business[
                business["space_id"] == space_id
            ]

            avg_utilization = (
                round(float(working["utilization"].mean()), 2)
                if not working.empty else None
            )

            if avg_utilization is None:
                classification = "INSUFFICIENT_DATA"

            elif avg_utilization < 30:
                classification = "UNDERUTILIZED"

            elif avg_utilization >= 85:
                classification = "HIGH_DEMAND"

            else:
                classification = "OPTIMAL"

            spaces.append({
                "space_id": int(space_id),
                "space_code": info["space_code"],
                "space_name": info["space_name"],
                "space_type": info["space_type"],
                "capacity": int(info["capacity"]),
                "average_occupancy": round(
                    float(group["occupancy_count"].mean()), 2
                ),
                "peak_occupancy": int(
                    group["occupancy_count"].max()
                ),
                "business_hours_utilization": avg_utilization,
                "overcrowding_readings": int(
                    group["overcrowded"].sum()
                ),
                "classification": classification,
            })

        overall = (
            round(
                float(
                    business["occupancy_count"].sum()
                    / business["capacity"].sum() * 100
                ), 2
            )
            if not business.empty else None
        )

        return {
            "facility_id": facility_id,
            "period_days": days,
            "total_readings": len(df),
            "business_hours_utilization": overall,
            "total_overcrowding_readings": int(
                df["overcrowded"].sum()
            ),
            "underutilized_spaces": sum(
                s["classification"] == "UNDERUTILIZED"
                for s in spaces
            ),
            "spaces": spaces,
        }

    def heatmap(
        self, facility_id: int, days: int = 30
    ):

        df = self.load_data(facility_id, days)

        if df.empty:
            return {"error": "No occupancy data available"}

        df = df[df["day_of_week"] < 5]

        heatmap = []

        for space_id, group in df.groupby("space_id"):

            hourly = group.groupby("hour")[
                "utilization"
            ].mean()

            heatmap.append({
                "space_id": int(space_id),
                "space_name": group["space_name"].iloc[0],
                "hours": [
                    {
                        "hour": hour,
                        "utilization": (
                            round(float(hourly.loc[hour]), 2)
                            if hour in hourly.index else None
                        ),
                    }
                    for hour in range(24)
                ],
            })

        return {
            "facility_id": facility_id,
            "period_days": days,
            "timezone": "Asia/Kolkata",
            "weekdays_only": True,
            "heatmap": heatmap,
        }



    def recommendations(
        self, facility_id: int, days: int = 30
    ):

        summary = self.utilization_summary(
            facility_id, days
        )

        if "error" in summary:
            return summary

        recommendations = []

        for space in summary["spaces"]:

            name = space["space_name"]
            utilization = space[
                "business_hours_utilization"
            ]

            if space["classification"] == "UNDERUTILIZED":

                recommendations.append({
                    "space_id": space["space_id"],
                    "space_name": name,
                    "type": "SPACE_OPTIMIZATION",
                    "priority": "MEDIUM",
                    "utilization_percent": utilization,
                    "recommendation": (
                        f"{name} has an average business "
                        f"hours utilization of {utilization}%. "
                        "Review hourly demand and consider "
                        "redistributing compatible activities "
                        "to this space during low-demand periods."
                    ),
                })

            if space["overcrowding_readings"] > 0:

                recommendations.append({
                    "space_id": space["space_id"],
                    "space_name": name,
                    "type": "OVERCROWDING_PREVENTION",
                    "priority": (
                        "HIGH"
                        if space["overcrowding_readings"] >= 5
                        else "MEDIUM"
                    ),
                    "overcrowding_readings": space[
                        "overcrowding_readings"
                    ],
                    "recommendation": (
                        f"{name} recorded "
                        f"{space['overcrowding_readings']} "
                        "overcrowding readings. "
                        "Review peak demand periods, "
                        "stagger bookings and redirect "
                        "occupants to suitable available spaces."
                    ),
                })

            if space["classification"] == "HIGH_DEMAND":

                recommendations.append({
                    "space_id": space["space_id"],
                    "space_name": name,
                    "type": "CAPACITY_OPTIMIZATION",
                    "priority": "HIGH",
                    "utilization_percent": utilization,
                    "recommendation": (
                        f"{name} has consistently high "
                        "utilization. Review additional "
                        "capacity and alternative spaces."
                    ),
                })

        recommendations.sort(
            key=lambda item: {
                "HIGH": 0,
                "MEDIUM": 1,
                "LOW": 2,
            }.get(item["priority"], 3)
        )

        return {
            "facility_id": facility_id,
            "period_days": days,
            "total_recommendations": len(recommendations),
            "recommendations": recommendations,
        }
