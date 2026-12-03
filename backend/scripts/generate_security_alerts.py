import os
from app.database import SessionLocal, engine
from app.services.security_alert_service import (
    SecurityAlertService,
)


def main():

    host = engine.url.host or ""

    is_local = (
        host in {"localhost", "127.0.0.1"}
        and engine.url.port == 5434
    )

    is_production_allowed = (
        host.endswith(".neon.tech")
        and os.getenv("ALLOW_PRODUCTION_GENERATION") == "true"
        and host == os.getenv("EXPECTED_PRODUCTION_DB_HOST")
    )

    if not (is_local or is_production_allowed):
        raise RuntimeError(
            "Database generation target is not authorized."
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