from app.database import SessionLocal, engine
from app.services.security_alert_service import (
    SecurityAlertService,
)


def main():

    if (
        engine.url.host not in {
            "localhost",
            "127.0.0.1",
        }
        or engine.url.port != 5434
    ):

        raise RuntimeError(
            "Safety check failed: expected local "
            "PostgreSQL on port 5434."
        )

    db = SessionLocal()

    try:

        service = SecurityAlertService(db)

        total_created = 0

        for facility_id in [1, 2, 3]:

            result = service.generate_alerts(
                facility_id,
                days=90,
            )

            print("\n" + "=" * 60)

            for key, value in result.items():
                print(f"{key}: {value}")

            total_created += result.get(
                "created_alerts",
                0,
            )

        print("\n" + "=" * 60)
        print(f"Total new alerts: {total_created}")
        print("Security alert generation completed.")

    finally:

        db.close()


if __name__ == "__main__":
    main()