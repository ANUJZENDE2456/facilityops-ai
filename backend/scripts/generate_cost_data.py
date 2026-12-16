"""
Generate synthetic financial data for the Cost Optimization module.

Run:
    python -m scripts.generate_cost_data

Safety:
    Local PostgreSQL on port 5434 is allowed.
    Neon requires explicit production authorization.
    Existing operational data is never modified.
"""

from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from statistics import median
from zoneinfo import ZoneInfo
import calendar
import math
import random
import os

from sqlalchemy import select, func

from app.database import SessionLocal
from app.database.session import engine

from app.models import (
    Facility,
    EnergyReading,
    Asset,
    MaintenanceRecord,
    OperationalExpense,
    FacilityBudget,
    Vendor,
    VendorContract,
    OptimizationInvestment,
)


IST = ZoneInfo("Asia/Kolkata")
TARIFF = Decimal("8.00")
RANDOM_SEED = 42

CATEGORIES = [
    "ENERGY",
    "MAINTENANCE",
    "SECURITY",
    "HOUSEKEEPING",
    "WATER",
    "IT_INFRASTRUCTURE",
    "ADMINISTRATION",
    "OTHER",
]

# Expected daily expenditure in INR.
DAILY_BASE_COST = {
    "ENERGY": 9000,
    "MAINTENANCE": 2500,
    "SECURITY": 4200,
    "HOUSEKEEPING": 2800,
    "WATER": 1100,
    "IT_INFRASTRUCTURE": 1800,
    "ADMINISTRATION": 1500,
    "OTHER": 800,
}

VENDOR_DEFINITIONS = [
    ("V001", "Demo Power Services", "ENERGY"),
    ("V002", "Demo Energy Solutions", "ENERGY"),
    ("V003", "Demo Mechanical Services", "MAINTENANCE"),
    ("V004", "Demo Technical Maintenance", "MAINTENANCE"),
    ("V005", "Demo Secure Services", "SECURITY"),
    ("V006", "Demo Surveillance Solutions", "SECURITY"),
    ("V007", "Demo Facility Care", "HOUSEKEEPING"),
    ("V008", "Demo Cleaning Solutions", "HOUSEKEEPING"),
    ("V009", "Demo Water Services", "WATER"),
    ("V010", "Demo IT Solutions", "IT_INFRASTRUCTURE"),
    ("V011", "Demo Network Services", "IT_INFRASTRUCTURE"),
    ("V012", "Demo Administrative Services", "ADMINISTRATION"),
]


def money(value):
    return Decimal(str(value)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


def shift_month(year, month, offset):
    index = year * 12 + month - 1 + offset
    return index // 12, index % 12 + 1


def date_range(start, end):
    current = start

    while current <= end:
        yield current
        current += timedelta(days=1)


def month_range(start, end):
    year, month = start.year, start.month

    while (year, month) <= (end.year, end.month):
        yield year, month
        year, month = shift_month(year, month, 1)


def verify_database():
    host = engine.url.host or ""
    port = engine.url.port

    is_local = (
        host in {"localhost", "127.0.0.1"}
        and port == 5434
    )

    is_production_allowed = (
        host.endswith(".neon.tech")
        and os.getenv("ALLOW_PRODUCTION_GENERATION") == "true"
        and host == os.getenv("EXPECTED_PRODUCTION_DB_HOST")
        and engine.url.database == os.getenv(
            "EXPECTED_PRODUCTION_DB_NAME"
        )
    )

    if not (is_local or is_production_allowed):
        raise RuntimeError(
            "Cost data generation target is not authorized."
        )

    print("Database safety check: PASS")
    print(f"Database target: {host}:{port}")
    print(f"Database name: {engine.url.database}")


def create_vendors(db):
    vendors = defaultdict(list)

    for code, name, category in VENDOR_DEFINITIONS:
        vendor = db.scalar(
            select(Vendor).where(Vendor.vendor_code == code)
        )

        if vendor is None:
            vendor = Vendor(
                vendor_code=code,
                vendor_name=name,
                service_category=category,
                contact_email=f"{code.lower()}@example.com",
                description="Synthetic demonstration vendor",
                status="ACTIVE",
            )

            db.add(vendor)

        vendors[category].append(vendor)

    db.flush()

    return vendors


def load_energy_costs(db, facility_id):
    """
    Calculate daily energy expenditure using only
    MAIN-METER-01 power readings.

    Assumes each reading represents one hour.
    Only complete 24-reading days are accepted.
    """

    rows = db.execute(
        select(
            EnergyReading.recorded_at,
            EnergyReading.power_kw,
        )
        .where(
            EnergyReading.facility_id == facility_id,
            EnergyReading.meter_id == "MAIN-METER-01",
        )
        .order_by(EnergyReading.recorded_at)
    ).all()

    daily_energy = defaultdict(Decimal)
    daily_hours = defaultdict(set)
    daily_counts = defaultdict(int)

    for recorded_at, power_kw in rows:
        local_time = recorded_at.astimezone(IST)
        day = local_time.date()

        if not math.isfinite(power_kw) or power_kw < 0:
            continue

        daily_energy[day] += Decimal(str(power_kw))
        daily_hours[day].add(local_time.hour)
        daily_counts[day] += 1

    daily_costs = {
        day: money(kwh * TARIFF)
        for day, kwh in daily_energy.items()
        if len(daily_hours[day]) == 24
        and daily_counts[day] == 24
    }

    return daily_costs


def load_maintenance_costs(db, facility_id, start, end):
    """
    Load completed maintenance records with recorded costs.
    Scheduled and in-progress work orders are excluded.
    """

    rows = db.execute(
        select(
            MaintenanceRecord.id,
            MaintenanceRecord.maintenance_date,
            MaintenanceRecord.cost_inr,
            MaintenanceRecord.issue_type,
        )
        .join(
            Asset,
            MaintenanceRecord.asset_id == Asset.id,
        )
        .where(
            Asset.facility_id == facility_id,
            MaintenanceRecord.status == "COMPLETED",
            MaintenanceRecord.cost_inr.is_not(None),
            MaintenanceRecord.cost_inr > 0,
            MaintenanceRecord.maintenance_date >= start,
            MaintenanceRecord.maintenance_date <= end,
        )
    ).all()

    return rows


def create_contracts(
    db,
    facility,
    vendors,
    start,
    rng,
    scale,
):
    contracts = []

    end_year, end_month = shift_month(
        start.year,
        start.month,
        23,
    )

    end = date(
        end_year,
        end_month,
        calendar.monthrange(end_year, end_month)[1],
    )

    contract_categories = [
        "ENERGY",
        "MAINTENANCE",
        "SECURITY",
        "SECURITY",
        "HOUSEKEEPING",
        "WATER",
        "IT_INFRASTRUCTURE",
        "ADMINISTRATION",
    ]

    category_index = defaultdict(int)
    category_counts = {
        category: contract_categories.count(category)
        for category in contract_categories
    }

    for index, category in enumerate(
        contract_categories,
        start=1,
    ):
        available = vendors[category]

        vendor = available[
            category_index[category] % len(available)
        ]

        category_index[category] += 1

        monthly_cost = money(
            DAILY_BASE_COST[category]
            * 30
            * scale
            / category_counts[category]
            * rng.uniform(0.85, 1.15)
        )

        utilization = rng.uniform(70, 98)
        sla = rng.uniform(88, 100)
        rating = rng.uniform(3.5, 4.9)

        # Inject inefficient vendor contracts.
        if index in {3, 7}:
            utilization = rng.uniform(35, 58)
            sla = rng.uniform(70, 85)
            rating = rng.uniform(2.2, 3.2)

        contract = VendorContract(
            vendor_id=vendor.id,
            facility_id=facility.id,
            contract_code=f"F{facility.id}-CON-{index:03d}",
            service_type=category,
            contract_value=money(monthly_cost * 24),
            monthly_cost=monthly_cost,
            currency="INR",
            start_date=start,
            end_date=end,
            sla_compliance=money(sla),
            utilization_percent=money(utilization),
            performance_rating=money(rating),
            status="ACTIVE",
            notes="Synthetic vendor contract for demonstration",
        )

        contracts.append(contract)

    db.add_all(contracts)

    return len(contracts)


def create_expenses(
    db,
    facility,
    vendors,
    start,
    end,
    rng,
    scale,
):
    energy_costs = load_energy_costs(
        db,
        facility.id,
    )

    maintenance_rows = load_maintenance_costs(
        db,
        facility.id,
        start,
        end,
    )

    if energy_costs:
        energy_baseline = float(
            median(energy_costs.values())
        )
    else:
        energy_baseline = (
            DAILY_BASE_COST["ENERGY"] * scale
        )

    expenses = []

    stats = {
        "energy_telemetry_days": 0,
        "estimated_energy_days": 0,
        "maintenance_records": 0,
        "injected_anomalies": 0,
    }

    for day in date_range(start, end):
        weekend = day.weekday() >= 5

        seasonal_factor = (
            1
            + 0.12
            * math.sin(
                2 * math.pi * (day.month - 3) / 12
            )
        )

        for category in CATEGORIES:
            source = "SYNTHETIC"
            subcategory = "ROUTINE_OPERATIONS"

            description = (
                f"Synthetic daily {category.lower()} expense"
            )

            if category == "ENERGY":
                if day in energy_costs:
                    amount = energy_costs[day]
                    source = "ENERGY_TELEMETRY"
                    subcategory = "ELECTRICITY"
                    description = (
                        "Estimated electricity expense from "
                        "main-meter hourly power readings "
                        "at INR 8 per kWh"
                    )

                    stats["energy_telemetry_days"] += 1

                else:
                    amount = money(
                        energy_baseline
                        * seasonal_factor
                        * (0.75 if weekend else 1)
                        * rng.uniform(0.85, 1.15)
                    )

                    subcategory = "ESTIMATED_ELECTRICITY"

                    stats["estimated_energy_days"] += 1

            else:
                base = DAILY_BASE_COST[category] * scale

                weekend_factor = (
                    0.65
                    if weekend and category in {
                        "HOUSEKEEPING",
                        "WATER",
                        "ADMINISTRATION",
                    }
                    else 1
                )

                amount = money(
                    base
                    * weekend_factor
                    * rng.uniform(0.8, 1.2)
                )

            # Inject unusual expenses into synthetic rows only.
            if (
                source == "SYNTHETIC"
                and rng.random() < 0.015
            ):
                amount = money(
                amount * Decimal(str(rng.uniform(2.0, 4.0)))
            )
                subcategory = "UNPLANNED_EXPENSE"
                description = (
                    f"Synthetic unexpected "
                    f"{category.lower()} expenditure"
                )

                stats["injected_anomalies"] += 1

            # Inject sustained monthly budget pressure.
            if (
                day.month in {5, 10}
                and category in {
                    "MAINTENANCE",
                    "SECURITY",
                }
            ):
                amount = money(amount * Decimal("1.35"))
            available_vendors = vendors.get(
                category,
                [],
            )

            vendor = (
                rng.choice(available_vendors)
                if available_vendors
                else None
            )

            expenses.append(
                OperationalExpense(
                    facility_id=facility.id,
                    vendor_id=vendor.id if vendor else None,
                    category=category,
                    subcategory=subcategory,
                    description=description,
                    amount=amount,
                    currency="INR",
                    expense_date=day,
                    payment_status="PAID",
                    source=source,
                    reference_number=(
                        f"COST-F{facility.id}-"
                        f"{day:%Y%m%d}-{category}"
                    ),
                )
            )

    # Add completed maintenance records as separate
    # corrective maintenance expenses.
    for record in maintenance_rows:
        expenses.append(
            OperationalExpense(
                facility_id=facility.id,
                vendor_id=None,
                category="MAINTENANCE",
                subcategory="COMPLETED_WORK_ORDER",
                description=(
                    f"Completed maintenance record "
                    f"{record.id}: {record.issue_type}"
                ),
                amount=money(record.cost_inr),
                currency="INR",
                expense_date=record.maintenance_date,
                payment_status="RECORDED",
                source="MAINTENANCE_RECORD",
                reference_number=f"MAINT-RECORD-{record.id}",
            )
        )

        stats["maintenance_records"] += 1

    db.add_all(expenses)

    stats["total_expenses"] = len(expenses)
    stats["total_expenditure"] = sum(
        (expense.amount for expense in expenses),
        Decimal("0.00"),
    )

    stats["energy_baseline"] = energy_baseline

    return stats


def create_budgets(
    db,
    facility,
    start,
    end,
    rng,
    scale,
    energy_baseline,
):
    budgets = []

    for year, month in month_range(start, end):
        days = calendar.monthrange(year, month)[1]

        for category in CATEGORIES:
            if category == "ENERGY":
                daily_cost = energy_baseline
            else:
                daily_cost = (
                    DAILY_BASE_COST[category] * scale
                )

            budget_amount = money(
                daily_cost
                * days
                * rng.uniform(0.95, 1.12)
            )

            budgets.append(
                FacilityBudget(
                    facility_id=facility.id,
                    category=category,
                    year=year,
                    month=month,
                    budget_amount=budget_amount,
                    currency="INR",
                    warning_threshold=Decimal("80.00"),
                    status="ACTIVE",
                )
            )

    db.add_all(budgets)

    return len(budgets)


def create_investments(db, facility, scale):
    projects = [
        {
            "name": "Smart HVAC Optimization",
            "category": "ENERGY",
            "investment": 180000,
            "monthly_savings": 24000,
        },
        {
            "name": "LED Lighting Retrofit",
            "category": "ENERGY",
            "investment": 95000,
            "monthly_savings": 14000,
        },
        {
            "name": "Predictive Maintenance Upgrade",
            "category": "MAINTENANCE",
            "investment": 120000,
            "monthly_savings": 18000,
        },
        {
            "name": "Workspace Consolidation",
            "category": "ADMINISTRATION",
            "investment": 60000,
            "monthly_savings": 12000,
        },
        {
            "name": "Vendor Contract Optimization",
            "category": "OTHER",
            "investment": 35000,
            "monthly_savings": 9000,
        },
    ]

    investments = []

    for project in projects:
        investments.append(
            OptimizationInvestment(
                facility_id=facility.id,
                investment_name=project["name"],
                category=project["category"],
                description=(
                    "Synthetic proposed investment. "
                    "Savings are estimates, not realized returns."
                ),
                investment_amount=money(
                    project["investment"] * scale
                ),
                expected_monthly_savings=money(
                    project["monthly_savings"] * scale
                ),
                actual_savings=None,
                evaluation_months=12,
                currency="INR",
                investment_date=None,
                status="PLANNED",
            )
        )

    db.add_all(investments)

    return len(investments)


def facility_has_cost_data(db, facility_id):
    models = [
        OperationalExpense,
        FacilityBudget,
        VendorContract,
        OptimizationInvestment,
    ]

    for model in models:
        count = db.scalar(
            select(func.count())
            .select_from(model)
            .where(model.facility_id == facility_id)
        )

        if count:
            return True

    return False


def main():
    verify_database()

    today = datetime.now(IST).date()

    start_year, start_month = shift_month(
        today.year,
        today.month,
        -12,
    )

    start = date(start_year, start_month, 1)
    end = today - timedelta(days=1)

    print("\n========== COST DATA GENERATION ==========")
    print(f"Period: {start} to {end}")
    print("Currency: INR")

    totals = defaultdict(int)
    total_expenditure = Decimal("0.00")

    with SessionLocal() as db:
        try:
            facilities = db.scalars(
                select(Facility).order_by(Facility.id)
            ).all()

            if not facilities:
                print("No facilities found.")
                return

            vendors = create_vendors(db)

            for index, facility in enumerate(facilities):
                print(
                    f"\nFacility {facility.id}: "
                    f"{facility.name}"
                )

                if facility_has_cost_data(
                    db,
                    facility.id,
                ):
                    print(
                        "Skipped: existing financial data found."
                    )
                    continue

                rng = random.Random(
                    RANDOM_SEED + facility.id
                )

                scale = 1.0 + index * 0.15

                contracts = create_contracts(
                    db,
                    facility,
                    vendors,
                    start,
                    rng,
                    scale,
                )

                stats = create_expenses(
                    db,
                    facility,
                    vendors,
                    start,
                    end,
                    rng,
                    scale,
                )

                budgets = create_budgets(
                    db,
                    facility,
                    start,
                    today,
                    rng,
                    scale,
                    stats["energy_baseline"],
                )

                investments = create_investments(
                    db,
                    facility,
                    scale,
                )

                totals["facilities"] += 1
                totals["contracts"] += contracts
                totals["expenses"] += stats["total_expenses"]
                totals["budgets"] += budgets
                totals["investments"] += investments

                totals["anomalies"] += (
                    stats["injected_anomalies"]
                )

                total_expenditure += (
                    stats["total_expenditure"]
                )

                print(
                    f"  Expenses: "
                    f"{stats['total_expenses']:,}"
                )

                print(
                    f"  Telemetry-derived energy days: "
                    f"{stats['energy_telemetry_days']}"
                )

                print(
                    f"  Estimated energy days: "
                    f"{stats['estimated_energy_days']}"
                )

                print(
                    f"  Linked maintenance records: "
                    f"{stats['maintenance_records']}"
                )

                print(
                    f"  Injected expense anomalies: "
                    f"{stats['injected_anomalies']}"
                )

                print(f"  Monthly budgets: {budgets}")
                print(f"  Vendor contracts: {contracts}")
                print(f"  Investments: {investments}")

                print(
                    f"  Total expenditure: "
                    f"INR {stats['total_expenditure']:,.2f}"
                )

            db.commit()

            print("\n========== GENERATION SUMMARY ==========")

            for key, value in totals.items():
                print(
                    f"{key.replace('_', ' ').title()}: "
                    f"{value:,}"
                )

            print(
                f"Total expenditure: "
                f"INR {total_expenditure:,.2f}"
            )

            print("\nCost data generation: SUCCESS")

        except Exception:
            db.rollback()
            print("Generation failed. Transaction rolled back.")
            raise


if __name__ == "__main__":
    main()