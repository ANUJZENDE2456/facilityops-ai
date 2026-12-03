import argparse
import math
import random
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import func, select

from app.database.session import SessionLocal
from app.models import Facility, Space, OccupancyReading


IST = ZoneInfo("Asia/Kolkata")

SPACE_PLAN = [
    ("WS-01", "Workspace A", "WORKSPACE", 1, 60),
    ("WS-02", "Workspace B", "WORKSPACE", 1, 50),
    ("WS-03", "Workspace C", "WORKSPACE", 2, 80),
    ("MR-01", "Meeting Room A", "MEETING_ROOM", 1, 12),
    ("MR-02", "Meeting Room B", "MEETING_ROOM", 2, 20),
    ("MR-03", "Conference Room", "MEETING_ROOM", 3, 40),
    ("CF-01", "Cafeteria", "CAFETERIA", 0, 100),
    ("RC-01", "Reception", "RECEPTION", 0, 25),
    ("TR-01", "Training Room", "TRAINING_ROOM", 3, 35),
    ("WS-04", "Flexible Workspace", "WORKSPACE", 3, 45),
]


def generate_occupancy(space, timestamp, rng):
    local_time = timestamp.astimezone(IST)

    hour = local_time.hour
    weekday = local_time.weekday()
    weekend = weekday >= 5

    capacity = space.capacity
    space_type = space.space_type

    if hour < 7 or hour >= 21:
        utilization = rng.uniform(0.0, 0.04)

    elif space_type == "WORKSPACE":
        peak = math.exp(-((hour - 13) / 4.5) ** 2)
        utilization = 0.10 + 0.75 * peak

    elif space_type == "MEETING_ROOM":
        morning = math.exp(-((hour - 11) / 2) ** 2)
        afternoon = math.exp(-((hour - 15) / 2) ** 2)

        utilization = 0.08 + 0.70 * max(
            morning, afternoon
        )

    elif space_type == "CAFETERIA":
        lunch = math.exp(-((hour - 13) / 1.5) ** 2)
        utilization = 0.05 + 0.90 * lunch

    elif space_type == "RECEPTION":
        morning = math.exp(-((hour - 9) / 2) ** 2)
        evening = math.exp(-((hour - 18) / 2) ** 2)

        utilization = 0.10 + 0.55 * max(
            morning, evening
        )

    else:
        utilization = (
            0.65 if 10 <= hour <= 16 else 0.05
        )

    # Reduced occupancy during weekends.
    if weekend:
        utilization *= 0.20

    # Simulate a consistently underutilized workspace.
    if space.space_code == "WS-04":
        utilization *= 0.35

    # Natural variation.
    utilization += rng.gauss(0, 0.06)

    # Inject occasional overcrowding events.
    if (
        not weekend
        and 9 <= hour <= 18
        and rng.random() < 0.015
    ):
        utilization = rng.uniform(1.05, 1.35)

    return max(0, round(capacity * utilization))


def generate_facility_data(db, facility, days, rng):
    existing = db.scalar(
        select(func.count(Space.id)).where(
            Space.facility_id == facility.id
        )
    )

    if existing:
        print(
            f"[SKIP] {facility.name}: "
            f"{existing} spaces already exist."
        )
        return

    end_time = datetime.now(timezone.utc).replace(
        minute=0,
        second=0,
        microsecond=0,
    )

    start_time = end_time - timedelta(
        hours=days * 24 - 1
    )

    total_readings = 0
    overcrowding_events = 0

    for code, name, space_type, floor, capacity in SPACE_PLAN:

        space = Space(
            facility_id=facility.id,
            space_code=code,
            space_name=name,
            space_type=space_type,
            floor=floor,
            capacity=capacity,
            status="ACTIVE",
        )

        db.add(space)
        db.flush()

        readings = []

        for hour in range(days * 24):

            timestamp = start_time + timedelta(hours=hour)

            count = generate_occupancy(
                space, timestamp, rng
            )

            if count > capacity:
                overcrowding_events += 1

            readings.append(
                OccupancyReading(
                    space_id=space.id,
                    recorded_at=timestamp,
                    occupancy_count=count,
                    source="SYNTHETIC",
                )
            )

            if len(readings) >= 500:
                db.add_all(readings)
                db.flush()

                total_readings += len(readings)
                readings = []

        if readings:
            db.add_all(readings)
            total_readings += len(readings)

    print(
        f"[CREATED] {facility.name} | "
        f"Spaces: {len(SPACE_PLAN)} | "
        f"Readings: {total_readings} | "
        f"Overcrowding readings: {overcrowding_events}"
    )


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic occupancy data."
    )

    parser.add_argument(
        "--days", type=int, default=90
    )

    args = parser.parse_args()

    if not 1 <= args.days <= 365:
        raise ValueError("Days must be between 1 and 365.")

    rng = random.Random(42)

    with SessionLocal() as db:
        try:
            facilities = db.scalars(
                select(Facility).order_by(Facility.id)
            ).all()

            if not facilities:
                print("No facilities found.")
                return

            for facility in facilities:
                generate_facility_data(
                    db, facility, args.days, rng
                )

            db.commit()

        except Exception:
            db.rollback()
            raise

    print("Occupancy data generation completed.")


if __name__ == "__main__":
    main()