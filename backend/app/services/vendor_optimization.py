from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Facility,
    Vendor,
    VendorContract,
    OperationalExpense,
)


IST = ZoneInfo("Asia/Kolkata")
ZERO = Decimal("0.00")


class VendorOptimization:

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def performance_score(contract):
        sla = float(contract.sla_compliance)

        utilization = float(
            contract.utilization_percent
        )

        rating = (
            float(contract.performance_rating)
            / 5 * 100
        )

        score = (
            sla * 0.40
            + utilization * 0.35
            + rating * 0.25
        )

        return round(score, 2)

    @staticmethod
    def classification(score):
        if score >= 90:
            return "EXCELLENT"

        if score >= 75:
            return "GOOD"

        if score >= 60:
            return "NEEDS_IMPROVEMENT"

        return "POOR"

    def analyze_facility(self, facility_id):
        facility = self.db.get(
            Facility,
            facility_id,
        )

        if facility is None:
            raise ValueError("Facility not found")

        today = datetime.now(IST).date()

        rows = self.db.execute(
            select(VendorContract, Vendor)
            .join(
                Vendor,
                VendorContract.vendor_id == Vendor.id,
            )
            .where(
                VendorContract.facility_id == facility_id,
                VendorContract.currency == "INR",
            )
            .order_by(VendorContract.id)
        ).all()

        contracts = []
        recommendations = []

        total_monthly_cost = ZERO
        total_contract_value = ZERO
        total_savings = ZERO

        classification_summary = defaultdict(int)

        active_contracts = 0

        for contract, vendor in rows:
            score = self.performance_score(
                contract
            )

            classification = self.classification(
                score
            )

            utilization = float(
                contract.utilization_percent
            )

            sla = float(
                contract.sla_compliance
            )

            days_to_expiry = (
                contract.end_date - today
            ).days

            is_active = (
                contract.status == "ACTIVE"
                and contract.start_date <= today
                and contract.end_date >= today
            )

            estimated_savings = ZERO
            unused_capacity_cost = ZERO

            issues = []

            if is_active:
                active_contracts += 1

                classification_summary[
                    classification
                ] += 1

                total_monthly_cost += (
                    contract.monthly_cost
                )

                total_contract_value += (
                    contract.contract_value
                )

                if utilization < 60:
                    unused_capacity_cost = (
                        contract.monthly_cost
                        * (
                            Decimal("100")
                            - contract.utilization_percent
                        )
                        / Decimal("100")
                    )

                    issues.append(
                        "LOW_UTILIZATION"
                    )

                    # Illustrative negotiation scenario:
                    # recover 30% of unused capacity cost.
                    estimated_savings = (
                        unused_capacity_cost
                        * Decimal("0.30")
                    )

                if sla < 85:
                    issues.append(
                        "LOW_SLA_COMPLIANCE"
                    )

                if float(
                    contract.performance_rating
                ) < 3:
                    issues.append(
                        "LOW_PERFORMANCE_RATING"
                    )

                if days_to_expiry <= 30:
                    issues.append(
                        "CONTRACT_EXPIRING"
                    )

                total_savings += estimated_savings

            contract_result = {
                "contract_id": contract.id,
                "contract_code": contract.contract_code,
                "vendor_id": vendor.id,
                "vendor_code": vendor.vendor_code,
                "vendor_name": vendor.vendor_name,
                "service_type": contract.service_type,
                "monthly_cost": float(
                    contract.monthly_cost
                ),
                "contract_value": float(
                    contract.contract_value
                ),
                "currency": contract.currency,
                "sla_compliance": sla,
                "utilization_percent": utilization,
                "performance_rating": float(
                    contract.performance_rating
                ),
                "performance_score": score,
                "classification": classification,
                "start_date": (
                    contract.start_date.isoformat()
                ),
                "end_date": (
                    contract.end_date.isoformat()
                ),
                "days_to_expiry": days_to_expiry,
                "status": contract.status,
                "is_active": is_active,
                "issues": issues,
                "unused_capacity_cost": round(
                    float(unused_capacity_cost),
                    2,
                ),
                "estimated_monthly_savings": round(
                    float(estimated_savings),
                    2,
                ),
            }

            contracts.append(contract_result)

            if not is_active:
                continue

            if "LOW_UTILIZATION" in issues:
                recommendations.append({
                    "contract_id": contract.id,
                    "vendor_name": vendor.vendor_name,
                    "type": "CONTRACT_OPTIMIZATION",
                    "priority": "HIGH",
                    "title": (
                        "Review underutilized vendor contract"
                    ),
                    "description": (
                        f"{vendor.vendor_name} has "
                        f"{utilization:.2f}% utilization. "
                        "Review contracted capacity and "
                        "negotiate suitable service levels."
                    ),
                    "estimated_monthly_savings": round(
                        float(estimated_savings),
                        2,
                    ),
                    "requires_approval": True,
                })

            if "LOW_SLA_COMPLIANCE" in issues:
                recommendations.append({
                    "contract_id": contract.id,
                    "vendor_name": vendor.vendor_name,
                    "type": "SLA_IMPROVEMENT",
                    "priority": "HIGH",
                    "title": "Review SLA violations",
                    "description": (
                        f"SLA compliance is {sla:.2f}%. "
                        "Request a corrective action plan "
                        "and review contractual obligations."
                    ),
                    "estimated_monthly_savings": 0.0,
                    "requires_approval": True,
                })

            if "LOW_PERFORMANCE_RATING" in issues:
                recommendations.append({
                    "contract_id": contract.id,
                    "vendor_name": vendor.vendor_name,
                    "type": "VENDOR_REVIEW",
                    "priority": "MEDIUM",
                    "title": "Review vendor performance",
                    "description": (
                        "Evaluate service quality and "
                        "compare alternative vendors "
                        "before contract renewal."
                    ),
                    "estimated_monthly_savings": 0.0,
                    "requires_approval": True,
                })

            if "CONTRACT_EXPIRING" in issues:
                recommendations.append({
                    "contract_id": contract.id,
                    "vendor_name": vendor.vendor_name,
                    "type": "CONTRACT_RENEWAL",
                    "priority": "HIGH",
                    "title": "Contract renewal required",
                    "description": (
                        f"Contract expires in "
                        f"{days_to_expiry} days. "
                        "Review performance, pricing "
                        "and service continuity."
                    ),
                    "estimated_monthly_savings": 0.0,
                    "requires_approval": True,
                })

        active = [
            row for row in contracts
            if row["is_active"]
        ]

        contracts.sort(
            key=lambda row: row["performance_score"]
        )

        return {
            "facility_id": facility.id,
            "facility_name": facility.name,
            "currency": "INR",
            "total_vendors": len({
                row["vendor_id"]
                for row in contracts
            }),
            "total_contracts": len(contracts),
            "active_contracts": active_contracts,
            "total_monthly_contract_cost": float(
                total_monthly_cost
            ),
            "total_active_contract_value": float(
                total_contract_value
            ),
            "average_vendor_score": round(
                sum(
                    row["performance_score"]
                    for row in active
                ) / len(active),
                2,
            ) if active else None,
            "average_utilization": round(
                sum(
                    row["utilization_percent"]
                    for row in active
                ) / len(active),
                2,
            ) if active else None,
            "underutilized_contracts": sum(
                row["utilization_percent"] < 60
                for row in active
            ),
            "low_sla_contracts": sum(
                row["sla_compliance"] < 85
                for row in active
            ),
            "expiring_contracts": sum(
                row["days_to_expiry"] <= 30
                for row in active
            ),
            "estimated_monthly_savings": round(
                float(total_savings),
                2,
            ),
            "estimated_annualized_savings": round(
                float(total_savings * 12),
                2,
            ),
            "classification_summary": dict(
                classification_summary
            ),
            "total_recommendations": len(
                recommendations
            ),
            "contracts": contracts,
            "recommendations": recommendations,
        }

    def vendor_expenditure(
        self,
        facility_id,
        start_date,
        end_date,
    ):
        self.get_facility(facility_id)

        if start_date > end_date:
            raise ValueError("Invalid date range")

        rows = self.db.execute(
            select(OperationalExpense, Vendor)
            .join(
                Vendor,
                OperationalExpense.vendor_id == Vendor.id,
            )
            .where(
                OperationalExpense.facility_id == facility_id,
                OperationalExpense.currency == "INR",
                OperationalExpense.expense_date >= start_date,
                OperationalExpense.expense_date <= end_date,
            )
        ).all()

        totals = {}

        for expense, vendor in rows:
            if vendor.id not in totals:
                totals[vendor.id] = {
                    "vendor_id": vendor.id,
                    "vendor_name": vendor.vendor_name,
                    "service_category": vendor.service_category,
                    "total_expenditure": ZERO,
                    "expense_count": 0,
                }

            totals[vendor.id][
                "total_expenditure"
            ] += expense.amount

            totals[vendor.id][
                "expense_count"
            ] += 1

        result = list(totals.values())

        result.sort(
            key=lambda row: row["total_expenditure"],
            reverse=True,
        )

        total = sum(
            (
                row["total_expenditure"]
                for row in result
            ),
            ZERO,
        )

        for row in result:
            row["total_expenditure"] = float(
                row["total_expenditure"]
            )

        return {
            "facility_id": facility_id,
            "currency": "INR",
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "total_vendor_expenditure": float(total),
            "total_vendors": len(result),
            "vendors": result,
        }

    def get_facility(self, facility_id):
        facility = self.db.get(
            Facility,
            facility_id,
        )

        if facility is None:
            raise ValueError("Facility not found")

        return facility