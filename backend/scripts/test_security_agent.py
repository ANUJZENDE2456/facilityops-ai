from app.database import SessionLocal
from app.agents.security_agent import SecurityAgent


def main():

    db = SessionLocal()

    try:

        agent = SecurityAgent(db)

        for facility_id in [1, 2, 3]:

            result = agent.analyze_facility(
                facility_id,
                days=30,
            )

            if "error" in result:
                print(result)
                continue

            print("\n" + "=" * 60)
            print(result["facility_name"])
            print("=" * 60)

            for key, value in result.items():

                if key not in [
                    "alerts",
                    "ml_summary",
                ]:
                    print(f"{key}: {value}")

            print("\nML Summary:")

            print(
                "Status:",
                result["ml_summary"]["status"],
            )

            print(
                "Detected anomalies:",
                result["ml_summary"]["total_anomalies"],
            )

            print("\nTop 5 Security Alerts:")

            for alert in result["alerts"][:5]:

                print(
                    f"[{alert['severity']}] "
                    f"{alert['alert_type']} | "
                    f"{alert['location']} | "
                    f"{alert['detection_method']}"
                )

    finally:

        db.close()


if __name__ == "__main__":
    main()