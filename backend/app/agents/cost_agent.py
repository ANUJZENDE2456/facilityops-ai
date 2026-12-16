from app.services.cost_analytics import CostAnalytics

from app.services.vendor_optimization import (
    VendorOptimization,
)

from app.services.roi_analytics import ROIAnalytics

from app.services.cost_ml_service import CostMLService


class CostAgent:

    def __init__(self, db):
        self.db = db

        self.analytics = CostAnalytics(db)
        self.vendors = VendorOptimization(db)
        self.roi = ROIAnalytics(db)
        self.ml = CostMLService(db)

    def analyze_facility(
        self,
        facility_id,
        days=30,
    ):
        expenditure = (
            self.analytics.expenditure_summary(
                facility_id,
                days,
            )
        )

        budget = self.analytics.budget_compliance(
            facility_id
        )

        vendor = self.vendors.analyze_facility(
            facility_id
        )

        roi = self.roi.analyze_facility(
            facility_id
        )

        try:
            anomalies = self.ml.analyze_anomalies(
                facility_id,
                days,
            )

        except FileNotFoundError:
            anomalies = {
                "status": "MODEL_UNAVAILABLE",
                "total_anomalies": None,
                "anomalies": [],
            }

        try:
            forecast = (
                self.ml.forecast_expenditure(
                    facility_id,
                    days=30,
                )
            )

        except FileNotFoundError:
            forecast = {
                "status": "MODEL_UNAVAILABLE",
                "forecasts": [],
            }

        except ValueError as exc:
            forecast = {
                "status": "INSUFFICIENT_HISTORY",
                "reason": str(exc),
                "forecasts": [],
            }

        recommendations = (
            self.build_recommendations(
                expenditure,
                budget,
                vendor,
                roi,
                anomalies,
            )
        )

        if budget["over_budget_categories"] > 0:
            financial_status = "ATTENTION_REQUIRED"

        elif budget["at_risk_categories"] > 0:
            financial_status = "AT_RISK"

        elif budget["unbudgeted_expenses"]:
            financial_status = "REVIEW_REQUIRED"

        elif budget["total_categories"] == 0:
            financial_status = "NO_BUDGET_DATA"

        elif (
            anomalies.get("total_anomalies") or 0
        ) > 0:
            financial_status = "REVIEW_REQUIRED"

        else:
            financial_status = "ON_TRACK"

        return {
            "facility_id": facility_id,
            "facility_name": (
                expenditure["facility_name"]
            ),
            "currency": "INR",
            "financial_status": financial_status,
            "period_days": days,
            "kpis": {
                "total_expenditure": (
                    expenditure["total_expenditure"]
                ),
                "average_daily_cost": (
                    expenditure["average_daily_cost"]
                ),
                "expenditure_change_percent": (
                    expenditure[
                        "expenditure_change_percent"
                    ]
                ),
                "highest_cost_category": (
                    expenditure[
                        "highest_cost_category"
                    ]
                ),
                "budget_utilization_percent": (
                    budget[
                        "budget_utilization_percent"
                    ]
                ),
                "over_budget_categories": (
                    budget["over_budget_categories"]
                ),
                "at_risk_categories": (
                    budget["at_risk_categories"]
                ),
                "expense_anomalies": (
                    anomalies.get("total_anomalies")
                ),
                "underutilized_contracts": (
                    vendor[
                        "underutilized_contracts"
                    ]
                ),
                "vendor_savings_opportunity": (
                    vendor[
                        "estimated_monthly_savings"
                    ]
                ),
                "predicted_30_day_expenditure": (
                    forecast.get(
                        "predicted_total_expenditure"
                    )
                ),
                "forecast_status": (
                    forecast["status"]
                ),
                "illustrative_portfolio_roi": (
                    roi[
                        "illustrative_annual_roi_percent"
                    ]
                ),
            },
            "expenditure": expenditure,
            "budget": budget,
            "vendor": vendor,
            "roi": roi,
            "anomalies": anomalies,
            "forecast": forecast,
            "total_recommendations": len(
                recommendations
            ),
            "recommendations": recommendations,
        }

    def build_recommendations(
        self,
        expenditure,
        budget,
        vendor,
        roi,
        anomalies,
    ):
        recommendations = []

        period = (
            f"{budget['year']}-"
            f"{budget['month']:02d}"
        )

        for row in budget["categories"]:

            if row["status"] not in {
                "OVER_BUDGET",
                "AT_RISK",
                "BUDGET_EXHAUSTED",
            }:
                continue

            category = row["category"]

            recommendations.append({
                "recommendation_key": (
                    f"BUDGET-{period}-{category}"
                ),
                "category": category,
                "title": (
                    f"Review {category.lower()} budget"
                ),
                "description": (
                    f"Budget status: {row['status']}. "
                    "Review spending drivers and "
                    "validate corrective actions."
                ),
                "priority": (
                    "HIGH"
                    if row["status"] == "OVER_BUDGET"
                    else "MEDIUM"
                ),
                "estimated_monthly_savings": 0.0,
                "implementation_cost": 0.0,
                "source_agent": "COST",
                "evidence": row,
                "requires_approval": True,
            })

        for row in budget["unbudgeted_expenses"]:
            recommendations.append({
                "recommendation_key": (
                    f"UNBUDGETED-{period}-"
                    f"{row['category']}"
                ),
                "category": row["category"],
                "title": "Review unbudgeted expenditure",
                "description": (
                    "Expenses exist without an active "
                    "category budget."
                ),
                "priority": "HIGH",
                "estimated_monthly_savings": 0.0,
                "implementation_cost": 0.0,
                "source_agent": "COST",
                "evidence": row,
                "requires_approval": True,
            })

        for row in vendor["recommendations"]:
            recommendations.append({
                "recommendation_key": (
                    f"VENDOR-{row['contract_id']}-"
                    f"{row['type']}"
                ),
                "category": "VENDOR",
                "title": row["title"],
                "description": (
                    row["description"]
                    + " Maintain required safety, "
                    "security and service levels."
                ),
                "priority": row["priority"],
                "estimated_monthly_savings": (
                    row["estimated_monthly_savings"]
                ),
                "implementation_cost": 0.0,
                "source_agent": "COST",
                "evidence": row,
                "requires_approval": True,
            })

        for row in anomalies.get(
            "anomalies", []
        ):
            if row["severity"] != "HIGH":
                continue

            recommendations.append({
                "recommendation_key": (
                    f"ANOMALY-{row['expense_id']}"
                ),
                "category": row["category"],
                "title": "Investigate unusual expense",
                "description": (
                    f"Expense INR {row['amount']:,.2f} "
                    f"is {row['cost_ratio']} times "
                    "the historical category median. "
                    "Validate before taking action."
                ),
                "priority": "HIGH",
                "estimated_monthly_savings": 0.0,
                "implementation_cost": 0.0,
                "source_agent": "COST",
                "evidence": row,
                "requires_approval": True,
            })

        for row in roi["investments"]:

            if (
                row["status"] != "PLANNED"
                or row["classification"] != "HIGH_VALUE"
            ):
                continue

            recommendations.append({
                "recommendation_key": (
                    f"ROI-{row['investment_id']}"
                ),
                "category": row["category"],
                "title": (
                    f"Evaluate {row['investment_name']}"
                ),
                "description": (
                    f"Projected ROI: "
                    f"{row['expected_roi_percent']}%. "
                    f"Payback: "
                    f"{row['payback_months']} months. "
                    "Validate feasibility and overlapping "
                    "savings before approval."
                ),
                "priority": "MEDIUM",
                "estimated_monthly_savings": (
                    row["expected_monthly_savings"]
                ),
                "implementation_cost": (
                    row["investment_amount"]
                ),
                "source_agent": "COST",
                "evidence": {
                    "investment_id": (
                        row["investment_id"]
                    ),
                    "expected_roi_percent": (
                        row["expected_roi_percent"]
                    ),
                    "payback_months": (
                        row["payback_months"]
                    ),
                },
                "requires_approval": True,
            })

        priority_order = {
            "CRITICAL": 4,
            "HIGH": 3,
            "MEDIUM": 2,
            "LOW": 1,
        }

        recommendations.sort(
            key=lambda row: priority_order.get(
                row["priority"],
                0,
            ),
            reverse=True,
        )

        return recommendations