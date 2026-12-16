from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Facility,
    OptimizationInvestment,
)


ZERO = Decimal("0.00")


class ROIAnalytics:

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def money(value):
        return float(
            value.quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )
        )

    @staticmethod
    def calculate_roi(investment, savings):
        if investment <= 0:
            return None

        return round(
            float(
                (savings - investment)
                / investment * 100
            ),
            2,
        )

    @staticmethod
    def calculate_payback(
        investment,
        monthly_savings,
    ):
        if monthly_savings <= 0:
            return None

        return round(
            float(investment / monthly_savings),
            2,
        )

    @staticmethod
    def classify_investment(
        roi,
        payback,
        evaluation_months,
    ):
        if roi is None or payback is None:
            return "INSUFFICIENT_RETURN"

        if roi < 0:
            return "NEGATIVE_RETURN"

        if roi >= 100 and payback <= 6:
            return "HIGH_VALUE"

        if roi >= 25 and payback <= 12:
            return "ATTRACTIVE"

        if payback <= evaluation_months:
            return "MODERATE"

        return "LOW_RETURN"

    def analyze_investment(self, investment):
        initial_cost = investment.investment_amount

        monthly_savings = (
            investment.expected_monthly_savings
        )

        evaluation_months = (
            investment.evaluation_months
        )

        projected_savings = (
            monthly_savings * evaluation_months
        )

        net_benefit = (
            projected_savings - initial_cost
        )

        expected_roi = self.calculate_roi(
            initial_cost,
            projected_savings,
        )

        payback = self.calculate_payback(
            initial_cost,
            monthly_savings,
        )

        classification = (
            self.classify_investment(
                expected_roi,
                payback,
                evaluation_months,
            )
        )

        actual_savings = investment.actual_savings

        actual_roi = None
        actual_net_benefit = None

        if actual_savings is not None:
            actual_roi = self.calculate_roi(
                initial_cost,
                actual_savings,
            )

            actual_net_benefit = self.money(
                actual_savings - initial_cost
            )

        cash_flow = []

        for month in range(
            evaluation_months + 1
        ):
            cumulative_savings = (
                monthly_savings * month
            )

            cumulative_net_benefit = (
                cumulative_savings - initial_cost
            )

            cash_flow.append({
                "month": month,
                "cumulative_savings": self.money(
                    cumulative_savings
                ),
                "cumulative_net_benefit": self.money(
                    cumulative_net_benefit
                ),
            })

        return {
            "investment_id": investment.id,
            "facility_id": investment.facility_id,
            "recommendation_id": (
                investment.recommendation_id
            ),
            "investment_name": (
                investment.investment_name
            ),
            "category": investment.category,
            "description": investment.description,
            "currency": investment.currency,
            "status": investment.status,
            "investment_amount": self.money(
                initial_cost
            ),
            "expected_monthly_savings": self.money(
                monthly_savings
            ),
            "evaluation_months": evaluation_months,
            "projected_total_savings": self.money(
                projected_savings
            ),
            "projected_net_benefit": self.money(
                net_benefit
            ),
            "expected_roi_percent": expected_roi,
            "payback_months": payback,
            "actual_savings": (
                self.money(actual_savings)
                if actual_savings is not None
                else None
            ),
            "actual_roi_percent": actual_roi,
            "actual_net_benefit": actual_net_benefit,
            "classification": classification,
            "investment_date": (
                investment.investment_date.isoformat()
                if investment.investment_date
                else None
            ),
            "requires_approval": (
                investment.status == "PLANNED"
            ),
            "cash_flow": cash_flow,
        }

    def get_investment(self, investment_id):
        investment = self.db.get(
            OptimizationInvestment,
            investment_id,
        )

        if investment is None:
            raise ValueError("Investment not found")

        return self.analyze_investment(
            investment
        )

    def analyze_facility(self, facility_id):
        facility = self.db.get(
            Facility,
            facility_id,
        )

        if facility is None:
            raise ValueError("Facility not found")

        investments = self.db.scalars(
            select(OptimizationInvestment)
            .where(
                OptimizationInvestment.facility_id
                == facility_id,
                OptimizationInvestment.currency
                == "INR",
            )
            .order_by(OptimizationInvestment.id)
        ).all()

        results = []

        status_summary = defaultdict(int)
        classification_summary = defaultdict(int)

        total_planned_investment = ZERO
        total_projected_monthly_savings = ZERO
        total_projected_annual_savings = ZERO

        actual_savings_reported = ZERO
        actual_investment_reported = ZERO

        actual_savings_records = 0

        for investment in investments:
            result = self.analyze_investment(
                investment
            )

            results.append(result)

            status_summary[
                investment.status
            ] += 1

            classification_summary[
                result["classification"]
            ] += 1

            if investment.status == "PLANNED":
                total_planned_investment += (
                    investment.investment_amount
                )

                total_projected_monthly_savings += (
                    investment.expected_monthly_savings
                )

                total_projected_annual_savings += (
                    investment.expected_monthly_savings
                    * 12
                )

            if (
                investment.actual_savings is not None
                and investment.status in {
                    "IN_PROGRESS",
                    "IMPLEMENTED",
                    "COMPLETED",
                }
            ):
                actual_savings_reported += (
                    investment.actual_savings
                )

                actual_investment_reported += (
                    investment.investment_amount
                )

                actual_savings_records += 1

        results.sort(
            key=lambda row: (
                row["expected_roi_percent"]
                if row["expected_roi_percent"]
                is not None
                else float("-inf")
            ),
            reverse=True,
        )

        planned = [
            row for row in results
            if row["status"] == "PLANNED"
        ]

        eligible = [
            row for row in planned
            if row["expected_roi_percent"]
            is not None
            and row["expected_roi_percent"] > 0
        ]

        best_investment = (
            eligible[0]
            if eligible
            else None
        )

        fastest_payback = min(
            [
                row for row in eligible
                if row["payback_months"] is not None
            ],
            key=lambda row: row["payback_months"],
            default=None,
        )

        illustrative_annual_roi = (
            self.calculate_roi(
                total_planned_investment,
                total_projected_annual_savings,
            )
        )

        return {
            "facility_id": facility.id,
            "facility_name": facility.name,
            "currency": "INR",
            "total_investments": len(results),
            "planned_investments": len(planned),
            "total_planned_investment": self.money(
                total_planned_investment
            ),
            "illustrative_monthly_savings": self.money(
                total_projected_monthly_savings
            ),
            "illustrative_annual_savings": self.money(
                total_projected_annual_savings
            ),
            "illustrative_annual_net_benefit": (
                self.money(
                    total_projected_annual_savings
                    - total_planned_investment
                )
            ),
            "illustrative_annual_roi_percent": (
                illustrative_annual_roi
            ),
            "actual_savings_records": (
                actual_savings_records
            ),
            "total_reported_actual_savings": (
                self.money(actual_savings_reported)
                if actual_savings_records
                else None
            ),
            "reported_actual_roi_percent": (
                self.calculate_roi(
                    actual_investment_reported,
                    actual_savings_reported,
                )
                if actual_savings_records
                else None
            ),
            "high_value_investments": sum(
                row["classification"] == "HIGH_VALUE"
                for row in planned
            ),
            "status_summary": dict(
                status_summary
            ),
            "classification_summary": dict(
                classification_summary
            ),
            "best_roi_investment": best_investment,
            "fastest_payback_investment": (
                fastest_payback
            ),
            "portfolio_savings_validated": False,
            "portfolio_note": (
                "Illustrative sum of independent project "
                "estimates. Savings may overlap and must "
                "be validated before portfolio approval."
            ),
            "investments": results,
        }