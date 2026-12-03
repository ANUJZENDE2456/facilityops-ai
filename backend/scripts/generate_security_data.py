"""
Generate synthetic security monitoring data.

Run from backend:
    python -m scripts.generate_security_data

Existing Energy, Maintenance and Occupancy data
are not modified.
"""
import os

import random
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select, func

from app.database import SessionLocal, engine
from app.models import (
    Facility,
    Space,
    AccessPoint,
    AccessEvent,
    CCTVEvent,
    VisitorLog,
)


random.seed(42)

DAYS = 90
IST = ZoneInfo("Asia/Kolkata")

ACCESS_POINTS = [
    ("AP-01", "Main Entrance", "ENTRANCE", 0, False),
    ("AP-02", "Main Exit", "EXIT", 0, False),
    ("AP-03", "Employee Entrance", "ENTRANCE", 0, False),
    ("AP-04", "Parking Entrance", "PARKING", 0, False),
    ("AP-05", "Server Room", "RESTRICTED", 2, True),
    ("AP-06", "Electrical Room", "RESTRICTED", 0, True),
    ("AP-07", "Administration Office", "RESTRICTED", 1, True),
    ("AP-08", "Emergency Exit", "EMERGENCY_EXIT", 0, False),
]

CCTV_SCENARIOS = [
    ("LOITERING", "MEDIUM"),
    ("TAILGATING", "HIGH"),
    ("RESTRICTED_AREA_INTRUSION", "HIGH"),
    ("UNATTENDED_OBJECT", "HIGH"),
    ("CAMERA_TAMPERING", "HIGH"),
    ("CROWD_FORMATION", "MEDIUM"),
    ("AFTER_HOURS_MOVEMENT", "MEDIUM"),
    ("EMERGENCY_EXIT_OBSTRUCTION", "CRITICAL"),
]


def create_access_event(
    point,
    person_code,
    timestamp,
    person_type="EMPLOYEE",
    direction="ENTRY",
    method="RFID",
    authorized=True,
    result="GRANTED",
    reason=None,
):
    return AccessEvent(
        access_point_id=point.id,
        person_code=person_code,
        person_type=person_type,
        access_method=method,
        direction=direction,
        access_result=result,
        denial_reason=reason,
        is_authorized=authorized,
        recorded_at=timestamp,
        source="SYNTHETIC",
    )


def generate_facility(db, facility, now):

    existing = db.scalar(
        select(func.count(AccessPoint.id)).where(
            AccessPoint.facility_id == facility.id
        )
    )

    if existing:
        print(
            f"[SKIPPED] {facility.name}: "
            "Security data already exists"
        )
        return

    spaces = db.scalars(
        select(Space).where(
            Space.facility_id == facility.id,
            Space.status == "ACTIVE",
        )
    ).all()

    points = {}

    for code, name, point_type, floor, restricted in ACCESS_POINTS:
        point = AccessPoint(
            facility_id=facility.id,
            access_point_code=code,
            access_point_name=name,
            access_point_type=point_type,
            floor=floor,
            is_restricted=restricted,
            status="ACTIVE",
        )

        db.add(point)
        points[code] = point

    db.flush()

    employees = [
        f"F{facility.id}-EMP-{i:03d}"
        for i in range(1, 101)
    ]

    access_events = []
    cctv_events = []
    visitor_logs = []

    injected_access_anomalies = 0
    suspicious_cctv_events = 0
    visitor_overstays = 0

    today = now.astimezone(IST).date()

    for day_index in range(DAYS):

        date = today - timedelta(
            days=DAYS - 1 - day_index
        )

        day = datetime(
            date.year,
            date.month,
            date.day,
            tzinfo=IST,
        )

        weekend = day.weekday() >= 5

        # ----------------------------------
        # 1. Normal employee access
        # ----------------------------------

        employee_count = (
            random.randint(5, 15)
            if weekend
            else random.randint(65, 95)
        )

        daily_employees = random.sample(
            employees,
            employee_count,
        )

        for employee in daily_employees:

            entry = day + timedelta(
                hours=random.randint(8, 10),
                minutes=random.randint(0, 59),
            )

            exit_time = entry + timedelta(
                hours=random.randint(7, 9),
                minutes=random.randint(0, 59),
            )

            entry_point = random.choice([
                points["AP-01"],
                points["AP-03"],
                points["AP-04"],
            ])

            if entry <= now:
                access_events.append(
                    create_access_event(
                        entry_point,
                        employee,
                        entry,
                    )
                )

            if exit_time <= now:
                access_events.append(
                    create_access_event(
                        points["AP-02"],
                        employee,
                        exit_time,
                        direction="EXIT",
                    )
                )

            # Authorized restricted-area visits
            employee_number = int(
                employee.split("-")[-1]
            )

            if employee_number <= 10:

                restricted_time = entry + timedelta(
                    hours=2
                )

                if restricted_time <= now:

                    access_events.append(
                        create_access_event(
                            random.choice([
                                points["AP-05"],
                                points["AP-06"],
                                points["AP-07"],
                            ]),
                            employee,
                            restricted_time,
                        )
                    )

        # ----------------------------------
        # 2. Inject abnormal access events
        # ----------------------------------

        for anomaly_index in range(
            random.randint(1, 4)
        ):

            scenario = random.choice([
                "RESTRICTED_DENIAL",
                "REPEATED_DENIAL",
                "AFTER_HOURS",
                "UNAUTHORIZED_GRANTED",
            ])

            person = (
                f"F{facility.id}-UNK-"
                f"{day_index:03d}-{anomaly_index}"
            )

            timestamp = day + timedelta(
                hours=random.randint(10, 17),
                minutes=random.randint(0, 59),
            )

            if scenario == "AFTER_HOURS":
                timestamp = day + timedelta(
                    hours=random.choice([0, 1, 2, 3, 23]),
                    minutes=random.randint(0, 59),
                )

            if timestamp > now:
                continue

            if scenario == "REPEATED_DENIAL":

                for attempt in range(
                    random.randint(3, 6)
                ):

                    attempt_time = timestamp + timedelta(
                        seconds=attempt * 30
                    )

                    if attempt_time > now:
                        continue

                    access_events.append(
                        create_access_event(
                            points["AP-03"],
                            person,
                            attempt_time,
                            person_type="UNKNOWN",
                            authorized=False,
                            result="DENIED",
                            reason="INVALID_CREDENTIAL",
                        )
                    )

                    injected_access_anomalies += 1

            elif scenario == "RESTRICTED_DENIAL":

                access_events.append(
                    create_access_event(
                        points["AP-05"],
                        person,
                        timestamp,
                        person_type="UNKNOWN",
                        authorized=False,
                        result="DENIED",
                        reason="RESTRICTED_AREA",
                    )
                )

                injected_access_anomalies += 1

            elif scenario == "UNAUTHORIZED_GRANTED":

                access_events.append(
                    create_access_event(
                        points["AP-06"],
                        person,
                        timestamp,
                        person_type="UNKNOWN",
                        authorized=False,
                        result="GRANTED",
                    )
                )

                injected_access_anomalies += 1

            else:

                access_events.append(
                    create_access_event(
                        points["AP-01"],
                        random.choice(employees),
                        timestamp,
                    )
                )

                injected_access_anomalies += 1

        # ----------------------------------
        # 3. Visitor registration and movement
        # ----------------------------------

        visitor_count = (
            random.randint(0, 2)
            if weekend
            else random.randint(3, 10)
        )

        for visitor_index in range(visitor_count):

            visitor_code = (
                f"F{facility.id}-VIS-"
                f"{day_index:03d}-{visitor_index:02d}"
            )

            check_in = day + timedelta(
                hours=random.randint(9, 15),
                minutes=random.randint(0, 59),
            )

            if check_in > now:
                continue

            expected_checkout = check_in + timedelta(
                hours=random.randint(1, 3)
            )

            overstay = random.random() < 0.06

            actual_checkout = (
                expected_checkout
                + timedelta(
                    minutes=random.randint(45, 180)
                )
                if overstay
                else expected_checkout
                - timedelta(
                    minutes=random.randint(0, 30)
                )
            )

            checkout = (
                actual_checkout
                if actual_checkout <= now
                else None
            )

            reference_time = checkout or now

            is_overstayed = (
                reference_time > expected_checkout
            )

            if is_overstayed:
                visitor_overstays += 1

            visit_status = (
                "CHECKED_OUT"
                if checkout
                else (
                    "OVERSTAYED"
                    if is_overstayed
                    else "CHECKED_IN"
                )
            )

            space = (
                random.choice(spaces)
                if spaces
                else None
            )

            visitor_logs.append(
                VisitorLog(
                    facility_id=facility.id,
                    visitor_code=visitor_code,
                    visitor_type=random.choice([
                        "GUEST",
                        "VENDOR",
                        "CONTRACTOR",
                        "CLIENT",
                    ]),
                    host_code=random.choice(employees),
                    purpose=random.choice([
                        "Business meeting",
                        "Technical support",
                        "Equipment inspection",
                        "Client visit",
                    ]),
                    authorized_space_id=(
                        space.id if space else None
                    ),
                    check_in_at=check_in,
                    expected_checkout_at=expected_checkout,
                    check_out_at=checkout,
                    pass_status=(
                        "EXPIRED"
                        if checkout or is_overstayed
                        else "ACTIVE"
                    ),
                    visit_status=visit_status,
                    source="SYNTHETIC",
                )
            )

            access_events.append(
                create_access_event(
                    points["AP-01"],
                    visitor_code,
                    check_in,
                    person_type="VISITOR",
                    method="QR_CODE",
                )
            )

            if checkout:

                access_events.append(
                    create_access_event(
                        points["AP-02"],
                        visitor_code,
                        checkout,
                        person_type="VISITOR",
                        direction="EXIT",
                        method="QR_CODE",
                    )
                )

        # ----------------------------------
        # 4. Synthetic CCTV event metadata
        # ----------------------------------

        for camera_index in range(1, 9):

            point = points[
                f"AP-{camera_index:02d}"
            ]

            for _ in range(
                random.randint(3, 8)
            ):

                timestamp = day + timedelta(
                    hours=random.randint(0, 23),
                    minutes=random.randint(0, 59),
                )

                if timestamp > now:
                    continue

                suspicious = random.random() < 0.035

                if suspicious:
                    event_type, severity = random.choice(
                        CCTV_SCENARIOS
                    )

                    suspicious_cctv_events += 1

                else:
                    event_type = "NORMAL_MOVEMENT"
                    severity = "LOW"

                cctv_events.append(
                    CCTVEvent(
                        facility_id=facility.id,
                        space_id=None,
                        camera_code=(
                            f"CAM-{camera_index:02d}"
                        ),
                        location=point.access_point_name,
                        event_type=event_type,
                        confidence=round(
                            random.uniform(0.75, 0.99),
                            3,
                        ),
                        person_count=random.randint(
                            0, 8
                        ),
                        duration_seconds=random.randint(
                            5, 180
                        ),
                        is_suspicious=suspicious,
                        severity=severity,
                        description=(
                            "Simulated "
                            + event_type.lower().replace(
                                "_", " "
                            )
                        ),
                        recorded_at=timestamp,
                        source="SYNTHETIC",
                    )
                )

    db.add_all(access_events)
    db.add_all(cctv_events)
    db.add_all(visitor_logs)

    db.flush()

    print(f"\n[CREATED] {facility.name}")
    print(f"Access points: {len(points)}")
    print(f"Access events: {len(access_events)}")
    print(f"CCTV events: {len(cctv_events)}")
    print(f"Visitor logs: {len(visitor_logs)}")
    print(
        f"Injected access anomalies: "
        f"{injected_access_anomalies}"
    )
    print(
        f"Suspicious CCTV events: "
        f"{suspicious_cctv_events}"
    )
    print(f"Visitor overstays: {visitor_overstays}")


def main():

    # Protect production from accidental generation.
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

    now = datetime.now(timezone.utc)

    db = SessionLocal()

    try:

        facilities = db.scalars(
            select(Facility).order_by(Facility.id)
        ).all()

        if not facilities:
            print("No facilities found.")
            return

        print("=" * 55)
        print("SYNTHETIC SECURITY DATA GENERATION")
        print("=" * 55)

        for facility in facilities:
            generate_facility(db, facility, now)

        db.commit()

        print("\n" + "=" * 55)
        print("Security data generation completed.")
        print("=" * 55)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()