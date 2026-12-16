from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo
import calendar

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Facility,
    OperationalExpense,
    FacilityBudget,
)


IST = ZoneInfo("Asia/Kolkata")
ZERO = Decimal("0.00")


class CostAnalytics:

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def today():
        return datetime.now(IST).date()

    @staticmethod
    def percentage(value, total):
        if total == 0:
            return None

        return round(float(value / total * 100), 2)

    def get_facility(self, facility_id):
        facility = self.db.get(Facility, facility_id)

        if facility is None:
            raise ValueError("Facility not found")

        return facility

    def load_expenses(self, facility_id, start, end):
        return self.db.scalars(
            select(OperationalExpense)
            .where(
                OperationalExpense.facility_id == facility_id,
                OperationalExpense.expense_date >= start,
                OperationalExpense.expense_date <= end,
                OperationalExpense.currency == "INR",
            )
            .order_by(OperationalExpense.expense_date)
        ).all()

    def expenditure_summary(
        self,
        facility_id,
        days=30,
    ):
        facility = self.get_facility(facility_id)

        end = self.today() - timedelta(days=1)
        start = end - timedelta(days=days - 1)

        expenses = self.load_expenses(
            facility_id,
            start,
            end,
        )

        previous_expenses = self.load_expenses(
            facility_id,
            start - timedelta(days=days),
            start - timedelta(days=1),
        )

        total = sum(
            (row.amount for row in expenses),
            ZERO,
        )

        previous_total = sum(
            (row.amount for row in previous_expenses),
            ZERO,
        )

        category_totals = defaultdict(Decimal)
        category_counts = defaultdict(int)
        daily_totals = defaultdict(Decimal)
        source_totals = defaultdict(Decimal)
        source_counts = defaultdict(int)

        for row in expenses:
            category_totals[row.category] += row.amount
            category_counts[row.category] += 1

            daily_totals[row.expense_date] += row.amount

            source_totals[row.source] += row.amount
            source_counts[row.source] += 1

        breakdown = [
            {
                "category": category,
                "total_cost": float(amount),
                "expense_count": category_counts[category],
                "percentage": self.percentage(
                    amount,
                    total,
                ),
            }
            for category, amount in sorted(
                category_totals.items(),
                key=lambda item: item[1],
                reverse=True,
            )
        ]

        daily_trends = [
            {
                "date": day.isoformat(),
                "total_cost": float(amount),
            }
            for day, amount in sorted(
                daily_totals.items()
            )
        ]

        source_breakdown = [
            {
                "source": source,
                "total_cost": float(amount),
                "expense_count": source_counts[source],
                "percentage": self.percentage(
                    amount,
                    total,
                ),
            }
            for source, amount in source_totals.items()
        ]

        change = (
            self.percentage(
                total - previous_total,
                previous_total,
            )
            if previous_expenses
            else None
        )

        return {
            "facility_id": facility.id,
            "facility_name": facility.name,
            "currency": "INR",
            "period_days": days,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "total_expenditure": float(total),
            "previous_period_expenditure": float(
                previous_total
            ),
            "expenditure_change_percent": change,
            "total_expenses": len(expenses),
            "days_with_expenses": len(daily_totals),
            "average_daily_cost": round(
                float(total / days),
                2,
            ),
            "highest_cost_category": (
                breakdown[0]["category"]
                if breakdown
                else None
            ),
            "highest_daily_cost": float(
                max(
                    daily_totals.values(),
                    default=ZERO,
                )
            ),
            "category_breakdown": breakdown,
            "daily_trends": daily_trends,
            "source_breakdown": source_breakdown,
        }

    def monthly_trends(
        self,
        facility_id,
        months=12,
    ):
        facility = self.get_facility(facility_id)

        today = self.today()
        end = today.replace(day=1) - timedelta(days=1)

        month_index = (
            end.year * 12 + end.month - months
        )

        start = date(
            month_index // 12,
            month_index % 12 + 1,
            1,
        )

        expenses = self.load_expenses(
            facility_id,
            start,
            end,
        )

        monthly_totals = defaultdict(Decimal)
        monthly_categories = defaultdict(
            lambda: defaultdict(Decimal)
        )

        for row in expenses:
            key = row.expense_date.strftime("%Y-%m")

            monthly_totals[key] += row.amount

            monthly_categories[key][
                row.category
            ] += row.amount

        trends = []
        previous = None

        for offset in range(months):
            index = month_index + offset

            year = index // 12
            month = index % 12 + 1

            key = f"{year:04d}-{month:02d}"

            has_data = key in monthly_totals

            total = (
                monthly_totals[key]
                if has_data
                else None
            )

            change = None

            if (
                total is not None
                and previous is not None
                and previous > 0
            ):
                change = self.percentage(
                    total - previous,
                    previous,
                )

            trends.append({
                "month": key,
                "total_cost": (
                    float(total)
                    if total is not None
                    else None
                ),
                "month_over_month_change": change,
                "categories": {
                    category: float(amount)
                    for category, amount in
                    monthly_categories[key].items()
                },
            })

            previous = total

        return {
            "facility_id": facility.id,
            "facility_name": facility.name,
            "currency": "INR",
            "period_months": months,
            "total_expenditure": float(
                sum(monthly_totals.values(), ZERO)
            ),
            "monthly_trends": trends,
        }

    def budget_compliance(
        self,
        facility_id,
        year=None,
        month=None,
    ):
        facility = self.get_facility(facility_id)

        today = self.today()

        year = year if year is not None else today.year
        month = month if month is not None else today.month

        if not 1 <= month <= 12:
            raise ValueError("Month must be between 1 and 12")

        start = date(year, month, 1)

        days_in_month = calendar.monthrange(
            year,
            month,
        )[1]

        month_end = date(
            year,
            month,
            days_in_month,
        )

        end = min(
            month_end,
            today - timedelta(days=1),
        )

        elapsed_days = max(
            0,
            (end - start).days + 1,
        )

        budgets = self.db.scalars(
            select(FacilityBudget)
            .where(
                FacilityBudget.facility_id == facility_id,
                FacilityBudget.year == year,
                FacilityBudget.month == month,
                FacilityBudget.currency == "INR",
                FacilityBudget.status == "ACTIVE",
            )
            .order_by(FacilityBudget.category)
        ).all()

        expenses = self.load_expenses(
            facility_id,
            start,
            end,
        )

        actual_by_category = defaultdict(Decimal)

        for expense in expenses:
            actual_by_category[
                expense.category
            ] += expense.amount

        results = []
        total_budget = ZERO

        for budget in budgets:
            allocated = budget.budget_amount

            actual = actual_by_category[
                budget.category
            ]

            utilization = self.percentage(
                actual,
                allocated,
            )

            projected = (
                actual / elapsed_days * days_in_month
                if elapsed_days > 0
                else None
            )

            if actual > allocated:
                status = "OVER_BUDGET"

            elif (
                utilization is not None
                and utilization >= 100
            ):
                status = "BUDGET_EXHAUSTED"

            elif (
                projected is not None
                and projected > allocated
            ):
                status = "AT_RISK"

            elif (
                utilization is not None
                and utilization >= float(
                    budget.warning_threshold
                )
            ):
                status = "WARNING"

            else:
                status = "ON_TRACK"

            total_budget += allocated

            results.append({
                "budget_id": budget.id,
                "category": budget.category,
                "budget_amount": float(allocated),
                "actual_expenditure": float(actual),
                "remaining_budget": float(
                    allocated - actual
                ),
                "utilization_percent": utilization,
                "projected_month_end_cost": (
                    round(float(projected), 2)
                    if projected is not None
                    else None
                ),
                "warning_threshold": float(
                    budget.warning_threshold
                ),
                "status": status,
            })

        total_actual = sum(
            actual_by_category.values(),
            ZERO,
        )

        budgeted_categories = {
            budget.category for budget in budgets
        }

        unbudgeted = [
            {
                "category": category,
                "actual_expenditure": float(amount),
            }
            for category, amount in
            actual_by_category.items()
            if category not in budgeted_categories
        ]

        return {
            "facility_id": facility.id,
            "facility_name": facility.name,
            "currency": "INR",
            "year": year,
            "month": month,
            "elapsed_days": elapsed_days,
            "days_in_month": days_in_month,
            "total_budget": float(total_budget),
            "total_actual_expenditure": float(
                total_actual
            ),
            "remaining_budget": float(
                total_budget - total_actual
            ),
            "budget_utilization_percent": (
                self.percentage(
                    total_actual,
                    total_budget,
                )
            ),
            "total_categories": len(results),
            "over_budget_categories": sum(
                row["status"] == "OVER_BUDGET"
                for row in results
            ),
            "at_risk_categories": sum(
                row["status"] == "AT_RISK"
                for row in results
            ),
            "unbudgeted_expenses": unbudgeted,
            "categories": results,
        }