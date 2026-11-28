from app.database import SessionLocal
from app.services.security_analytics import SecurityAnalytics


def main():

    db = SessionLocal()

    try:

        service = SecurityAnalytics(db)

        facility_id = 1

        access = service.access_analytics(
            facility_id,
            days=30,
        )

        cctv = service.cctv_analytics(
            facility_id,
            days=30,
        )

        visitors = service.visitor_analytics(
            facility_id,
            days=30,
        )

        print("\n========== ACCESS ANALYTICS ==========")

        for key in [
            "total_events",
            "granted_events",
            "denied_events",
            "unauthorized_events",
            "denial_rate",
        ]:
            print(f"{key}: {access[key]}")

        print(
            "Daily trend records:",
            len(access["daily_trends"]),
        )

        print(
            "Hourly distribution records:",
            len(access["hourly_distribution"]),
        )

        print(
            "Access points:",
            len(access["access_points"]),
        )

        print("\n========== CCTV ANALYTICS ==========")

        for key in [
            "total_events",
            "suspicious_events",
            "normal_events",
            "suspicious_event_rate",
            "event_type_distribution",
        ]:
            print(f"{key}: {cctv[key]}")

        print("\n========== VISITOR ANALYTICS ==========")

        for key in [
            "total_visitors",
            "active_visitors",
            "checked_out_visitors",
            "overstayed_visitors",
            "active_overstays",
            "average_visit_duration_minutes",
        ]:
            print(f"{key}: {visitors[key]}")

        if visitors["visitors"]:

            visitor_code = visitors["visitors"][0][
                "visitor_code"
            ]

            movement = service.visitor_movement(
                facility_id,
                visitor_code,
            )

            print("\n========== VISITOR MOVEMENT ==========")
            print(movement)

        print("\nSecurity analytics test completed.")

    finally:

        db.close()


if __name__ == "__main__":
    main()