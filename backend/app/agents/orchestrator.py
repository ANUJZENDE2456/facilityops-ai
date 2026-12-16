import logging

from datetime import datetime, timezone

from sqlalchemy import select, func

from app.models import Facility, EnergyReading

from app.agents.energy_agent import EnergyAgent
from app.agents.maintenance_agent import MaintenanceAgent
from app.agents.occupancy_agent import OccupancyAgent
from app.agents.security_agent import SecurityAgent
from app.agents.cost_agent import CostAgent


logger = logging.getLogger(__name__)

PRIORITY_ORDER = {
    "CRITICAL": 4,
    "HIGH": 3,
    "MEDIUM": 2,
    "LOW": 1,
}


class FacilityOrchestrator:

    def __init__(self, db):
        self.db = db

    # ==========================================
    # FACILITY VALIDATION
    # ==========================================

    def get_facility(self, facility_id):
        facility = self.db.get(
            Facility,
            facility_id,
        )

        if facility is None:
            raise ValueError("Facility not found")

        return facility

    # ==========================================
    # ENERGY TELEMETRY FRESHNESS
    # ==========================================

    def get_energy_freshness(self, facility_id):

        latest = self.db.scalar(
            select(
                func.max(EnergyReading.recorded_at)
            ).where(
                EnergyReading.facility_id == facility_id
            )
        )

        if latest is None:
            return {
                "status": "NO_DATA",
                "latest_reading": None,
                "age_hours": None,
            }

        if latest.tzinfo is None:
            latest = latest.replace(
                tzinfo=timezone.utc
            )

        age_hours = (
            datetime.now(timezone.utc) - latest
        ).total_seconds() / 3600

        return {
            "status": (
                "STALE"
                if age_hours > 2
                else "FRESH"
            ),
            "latest_reading": latest.isoformat(),
            "age_hours": round(age_hours, 2),
        }

    # ==========================================
    # SAFE AGENT EXECUTION
    # ==========================================

    def execute_agent(self, name, operation):

        started = datetime.now(timezone.utc)

        try:
            with self.db.begin_nested():
                result = operation()

                if not isinstance(result, dict):
                    raise ValueError(
                        "Invalid agent response"
                    )

                if result.get("error"):
                    raise ValueError(
                        "Agent returned an error"
                    )

            elapsed = (
                datetime.now(timezone.utc) - started
            ).total_seconds()

            return {
                "agent": name,
                "status": "AVAILABLE",
                "execution_seconds": round(elapsed, 3),
                "data": result,
                "error": None,
            }

        except Exception as exc:

            logger.exception(
                "Agent execution failed: %s",
                name,
            )

            elapsed = (
                datetime.now(timezone.utc) - started
            ).total_seconds()

            return {
                "agent": name,
                "status": "UNAVAILABLE",
                "execution_seconds": round(elapsed, 3),
                "data": None,
                "error": type(exc).__name__,
            }

    # ==========================================
    # COLLECT ALL FIVE AGENTS
    # ==========================================

    def collect_agent_data(
        self,
        facility_id,
        days=30,
    ):

        self.get_facility(facility_id)

        if not 1 <= days <= 90:
            raise ValueError(
                "Days must be between 1 and 90"
            )

        def energy_analysis():

            result = EnergyAgent().run(
                db=self.db,
                facility_id=facility_id,
                window_hours=days * 24,
            )

            consumption = result.get("consumption", {})
            cost_analysis = result.get("cost_analysis", {})

            total_energy = consumption.get("total_energy_kwh")
            tariff = cost_analysis.get("tariff_per_kwh")

            estimated_cost = (
                round(total_energy * tariff, 2)
                if total_energy is not None and tariff is not None
                else None
            )

            return {
                **result,
                "kpis": {
                    "total_energy_kwh": total_energy,
                    "average_power_kw": consumption.get("average_power_kw"),
                    "peak_power_kw": consumption.get("peak_power_kw"),
                    "cost_inr": estimated_cost,
                    "tariff_per_kwh": tariff,
                    "analysis_window": result.get("analysis_window"),
                    "period_days": days,
                    "cost_basis": "ENERGY_AGENT_CONSUMPTION",
                },
                "telemetry": self.get_energy_freshness(facility_id),
            }

        operations = {
            "energy": energy_analysis,

            "maintenance": lambda: (
                MaintenanceAgent(self.db)
                .analyze_facility(facility_id)
            ),

            "occupancy": lambda: (
                OccupancyAgent(self.db)
                .analyze_facility(facility_id)
            ),

            "security": lambda: (
                SecurityAgent(self.db)
                .analyze_facility(
                    facility_id,
                    days=days,
                )
            ),

            "cost": lambda: (
                CostAgent(self.db)
                .analyze_facility(
                    facility_id,
                    days=days,
                )
            ),
        }

        return {
            name: self.execute_agent(
                name,
                operation,
            )
            for name, operation in operations.items()
        }

    # ==========================================
    # RECOMMENDATION BUILDER
    # ==========================================

    @staticmethod
    def recommendation(
        key,
        agents,
        category,
        title,
        description,
        priority,
        evidence,
        action,
    ):

        return {
            "recommendation_key": key,
            "source_agents": agents,
            "category": category,
            "title": title,
            "description": description,
            "priority": priority,
            "evidence": evidence,
            "recommended_action": action,
            "estimated_monthly_savings": None,
            "savings_validated": False,
            "requires_approval": True,
            "status": "PROPOSED",
        }

    # ==========================================
    # CROSS-AGENT CORRELATION
    # ==========================================

    def correlate_findings(self, results):

        recommendations = []

        def available(name):
            return (
                results[name]["status"]
                == "AVAILABLE"
            )

        def data(name):
            return results[name]["data"] or {}

        energy = data("energy")
        maintenance = data("maintenance")
        occupancy = data("occupancy")
        security = data("security")
        cost = data("cost")

        energy_kpis = energy.get("kpis", {})
        energy_telemetry = energy.get("telemetry", {})

        cost_kpis = cost.get("kpis", {})
        budget = cost.get("budget", {})
        vendor = cost.get("vendor", {})

        # Separate stale telemetry from current
        # equipment health risks.

        maintenance_alerts = maintenance.get(
            "alerts", []
        )

        stale_assets = [
            row for row in maintenance_alerts
            if row.get("alert_type") == "STALE_TELEMETRY"
        ]

        critical_assets = [
            row for row in maintenance_alerts
            if (
                row.get("alert_type") == "EQUIPMENT_HEALTH"
                and row.get("priority") in {
                    "HIGH", "CRITICAL"
                }
            )
        ]

        occupancy_spaces = occupancy.get(
            "spaces", []
        )

        stale_spaces = [
            row for row in occupancy_spaces
            if row.get("status") == "STALE_TELEMETRY"
        ]

        fresh_spaces = [
            row for row in occupancy_spaces
            if (
                row.get("telemetry_age_hours") is not None
                and 0 <= row["telemetry_age_hours"] <= 2
            )
        ]

        overcrowded_spaces = [
            row for row in fresh_spaces
            if row.get("status") == "OVERCROWDED"
        ]

        low_utilization_spaces = [
            row for row in fresh_spaces
            if row.get("status") == "LOW_UTILIZATION"
        ]

        budget_risks = [
            row for row in budget.get("categories", [])
            if row.get("status") in {
                "AT_RISK",
                "OVER_BUDGET",
                "BUDGET_EXHAUSTED",
            }
        ]

        # ------------------------------------------
        # RULE 1: CROSS-AGENT DATA QUALITY
        # ------------------------------------------

        if (
            energy_telemetry.get("status") == "STALE"
            or stale_assets
            or stale_spaces
        ):

            recommendations.append(
                self.recommendation(
                    key="CROSS-DATA-QUALITY",
                    agents=[
                        name
                        for name, condition in [
                            (
                                "ENERGY",
                                energy_telemetry.get(
                                    "status"
                                ) == "STALE",
                            ),
                            ("MAINTENANCE", bool(stale_assets)),
                            ("OCCUPANCY", bool(stale_spaces)),
                        ]
                        if condition
                    ],
                    category="DATA_QUALITY",
                    title="Restore operational telemetry",
                    description=(
                        "Outdated telemetry limits reliable "
                        "current operational decisions."
                    ),
                    priority="HIGH",
                    evidence={
                        "energy_telemetry": energy_telemetry,
                        "stale_assets": len(stale_assets),
                        "stale_spaces": len(stale_spaces),
                    },
                    action=(
                        "Verify data ingestion, sensor "
                        "connectivity and timestamps before "
                        "making operational changes."
                    ),
                )
            )

        # ------------------------------------------
        # RULE 2: ENERGY + OCCUPANCY
        # ------------------------------------------

        if (
            available("energy")
            and available("occupancy")
            and energy_telemetry.get("status") == "FRESH"
            and low_utilization_spaces
        ):

            recommendations.append(
                self.recommendation(
                    key="CROSS-ENERGY-OCCUPANCY",
                    agents=["ENERGY", "OCCUPANCY"],
                    category="ENERGY_EFFICIENCY",
                    title="Review occupancy-based energy schedules",
                    description=(
                        "Fresh occupancy observations identify "
                        "underutilized spaces. Energy schedules "
                        "may benefit from further investigation."
                    ),
                    priority="MEDIUM",
                    evidence={
                        "underutilized_spaces": [
                            {
                                "space_code": row.get("space_code"),
                                "utilization": row.get(
                                    "utilization_percent"
                                ),
                                "recorded_at": row.get("recorded_at"),
                            }
                            for row in low_utilization_spaces
                        ],
                        "energy_telemetry": energy_telemetry,
                    },
                    action=(
                        "Compare time-aligned occupancy and "
                        "zone-level HVAC and lighting consumption "
                        "before adjusting schedules."
                    ),
                )
            )

        # ------------------------------------------
        # RULE 3: ENERGY + MAINTENANCE
        # ------------------------------------------

        if (
            available("energy")
            and available("maintenance")
            and energy_telemetry.get("status") == "FRESH"
            and critical_assets
        ):

            recommendations.append(
                self.recommendation(
                    key="CROSS-ENERGY-MAINTENANCE",
                    agents=["ENERGY", "MAINTENANCE"],
                    category="EQUIPMENT_EFFICIENCY",
                    title="Investigate equipment energy efficiency",
                    description=(
                        "Equipment health alerts justify "
                        "investigating possible energy inefficiency. "
                        "A causal relationship has not been established."
                    ),
                    priority="HIGH",
                    evidence={
                        "equipment_alerts": critical_assets,
                        "energy_kpis": energy_kpis,
                    },
                    action=(
                        "Inspect flagged equipment and compare "
                        "asset-level power consumption with "
                        "maintenance observations."
                    ),
                )
            )

        # ------------------------------------------
        # RULE 4: MAINTENANCE + COST
        # ------------------------------------------

        maintenance_budget = next(
            (
                row for row in budget_risks
                if row.get("category") == "MAINTENANCE"
            ),
            None,
        )

        if (
            available("maintenance")
            and available("cost")
            and maintenance_budget
        ):

            recommendations.append(
                self.recommendation(
                    key="CROSS-MAINTENANCE-COST",
                    agents=["MAINTENANCE", "COST"],
                    category="MAINTENANCE_OPTIMIZATION",
                    title="Review maintenance expenditure and priorities",
                    description=(
                        "Maintenance expenditure requires budget "
                        "review. Equipment condition and telemetry "
                        "quality should guide spending decisions."
                    ),
                    priority="HIGH",
                    evidence={
                        "budget": maintenance_budget,
                        "equipment_health_alerts": len(
                            critical_assets
                        ),
                        "stale_assets": len(stale_assets),
                    },
                    action=(
                        "Review work-order costs, validate equipment "
                        "condition and prioritize essential preventive "
                        "maintenance. Do not defer critical repairs "
                        "solely to meet budget targets."
                    ),
                )
            )

        # ------------------------------------------
        # RULE 5: OCCUPANCY + COST
        # ------------------------------------------

        if (
            available("occupancy")
            and available("cost")
            and low_utilization_spaces
        ):

            recommendations.append(
                self.recommendation(
                    key="CROSS-OCCUPANCY-COST",
                    agents=["OCCUPANCY", "COST"],
                    category="RESOURCE_ALLOCATION",
                    title="Evaluate workspace utilization",
                    description=(
                        "Underutilized spaces may present "
                        "resource allocation opportunities."
                    ),
                    priority="MEDIUM",
                    evidence={
                        "underutilized_spaces": len(
                            low_utilization_spaces
                        ),
                        "space_codes": [
                            row.get("space_code")
                            for row in low_utilization_spaces
                        ],
                        "operational_expenditure": cost_kpis.get(
                            "total_expenditure"
                        ),
                    },
                    action=(
                        "Validate sustained low occupancy using "
                        "historical utilization before considering "
                        "workspace consolidation."
                    ),
                )
            )

        # ------------------------------------------
        # RULE 6: SECURITY + OCCUPANCY
        # ------------------------------------------

        if (
            available("security")
            and available("occupancy")
            and overcrowded_spaces
        ):

            recommendations.append(
                self.recommendation(
                    key="CROSS-SECURITY-OCCUPANCY",
                    agents=["SECURITY", "OCCUPANCY"],
                    category="FACILITY_SAFETY",
                    title="Review overcrowding and access safety",
                    description=(
                        "Fresh occupancy readings indicate "
                        "spaces operating above capacity."
                    ),
                    priority="HIGH",
                    evidence={
                        "overcrowded_spaces": [
                            {
                                "space_code": row.get("space_code"),
                                "capacity": row.get("capacity"),
                                "occupancy": row.get(
                                    "current_occupancy"
                                ),
                            }
                            for row in overcrowded_spaces
                        ],
                        "security_alerts_in_period": security.get(
                            "total_alerts"
                        ),
                    },
                    action=(
                        "Verify occupancy limits, emergency access "
                        "and evacuation readiness. Review security "
                        "events at matching locations and times."
                    ),
                )
            )

        # ------------------------------------------
        # RULE 7: SECURITY + COST
        # ------------------------------------------

        security_contracts = [
            row for row in vendor.get("contracts", [])
            if (
                row.get("is_active")
                and "SECURITY" in str(
                    row.get("service_type", "")
                ).upper()
                and row.get("issues")
            )
        ]

        if (
            available("security")
            and available("cost")
            and security_contracts
        ):

            recommendations.append(
                self.recommendation(
                    key="CROSS-SECURITY-COST",
                    agents=["SECURITY", "COST"],
                    category="VENDOR_OPTIMIZATION",
                    title="Review security contract performance",
                    description=(
                        "Security vendor performance or utilization "
                        "issues require contractual review."
                    ),
                    priority="HIGH",
                    evidence={
                        "contracts": security_contracts,
                        "security_alerts_in_period": security.get(
                            "total_alerts"
                        ),
                        "severity_summary": security.get(
                            "severity_summary", {}
                        ),
                    },
                    action=(
                        "Review SLA performance and negotiate "
                        "contract improvements without reducing "
                        "mandatory security coverage or safety."
                    ),
                )
            )

        # ------------------------------------------
        # RULE 8: ENERGY + COST
        # ------------------------------------------

        energy_budget = next(
            (
                row for row in budget_risks
                if row.get("category") == "ENERGY"
            ),
            None,
        )

        if (
            available("energy")
            and available("cost")
            and (
                energy_budget
                or cost_kpis.get(
                    "highest_cost_category"
                ) == "ENERGY"
            )
        ):

            recommendations.append(
                self.recommendation(
                    key="CROSS-ENERGY-COST",
                    agents=["ENERGY", "COST"],
                    category="COST_OPTIMIZATION",
                    title="Prioritize energy expenditure review",
                    description=(
                        "Energy is a major financial consideration. "
                        "Review historical energy analytics alongside "
                        "recorded financial estimates."
                    ),
                    priority=(
                        "HIGH" if energy_budget else "MEDIUM"
                    ),
                    evidence={
                        "energy_budget": energy_budget,
                        "energy_kpis": energy_kpis,
                        "energy_telemetry": energy_telemetry,
                        "energy_expenses": [
                            row
                            for row in cost.get(
                                "expenditure", {}
                            ).get(
                                "category_breakdown", []
                            )
                            if row.get("category") == "ENERGY"
                        ],
                    },
                    action=(
                        "Validate electricity consumption, tariff "
                        "assumptions and off-hours usage before "
                        "estimating achievable savings."
                    ),
                )
            )

        recommendations.sort(
            key=lambda row: PRIORITY_ORDER.get(
                row["priority"], 0
            ),
            reverse=True,
        )

        return recommendations

    # ==========================================
    # UNIFIED FACILITY ANALYSIS
    # ==========================================

    def analyze_facility(
        self,
        facility_id,
        days=30,
    ):

        facility = self.get_facility(facility_id)

        results = self.collect_agent_data(
            facility_id,
            days,
        )

        recommendations = self.correlate_findings(
            results
        )

        energy = results["energy"]["data"] or {}
        maintenance = results["maintenance"]["data"] or {}
        occupancy = results["occupancy"]["data"] or {}
        security = results["security"]["data"] or {}
        cost = results["cost"]["data"] or {}

        energy_kpis = energy.get("kpis", {})
        cost_kpis = cost.get("kpis", {})

        available_agents = sum(
            row["status"] == "AVAILABLE"
            for row in results.values()
        )

        priority_summary = {
            priority: sum(
                row["priority"] == priority
                for row in recommendations
            )
            for priority in PRIORITY_ORDER
        }

        stale_assets = sum(
            row.get("alert_type") == "STALE_TELEMETRY"
            for row in maintenance.get("alerts", [])
        )

        stale_spaces = sum(
            row.get("status") == "STALE_TELEMETRY"
            for row in occupancy.get("spaces", [])
        )

        data_quality_warning = (
            energy.get("telemetry", {}).get("status")
            in {"STALE", "NO_DATA"}
            or stale_assets > 0
            or stale_spaces > 0
        )

        if available_agents < 5:
            overall_status = "PARTIAL_ANALYSIS"

        elif (
            priority_summary["CRITICAL"] > 0
            or priority_summary["HIGH"] > 0
            or cost.get("financial_status") in {
                "AT_RISK",
                "ATTENTION_REQUIRED",
                "REVIEW_REQUIRED",
            }
        ):
            overall_status = "ATTENTION_REQUIRED"

        elif data_quality_warning:
            overall_status = "DATA_QUALITY_WARNING"

        else:
            overall_status = "REVIEW_REQUIRED"

        return {
            "facility_id": facility.id,
            "facility_name": facility.name,
            "period_days": days,
            "analyzed_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "overall_status": overall_status,

            "agent_summary": {
                "total_agents": 5,
                "available_agents": available_agents,
                "unavailable_agents": 5 - available_agents,
                "agents": [
                    {
                        "agent": name,
                        "status": row["status"],
                        "execution_seconds": row[
                            "execution_seconds"
                        ],
                        "error": row["error"],
                    }
                    for name, row in results.items()
                ],
            },

            "kpis": {
                "energy_consumption_kwh": energy_kpis.get(
                    "total_energy_kwh"
                ),
                "estimated_energy_cost": energy_kpis.get(
                    "cost_inr"
                ),
                "peak_power_kw": energy_kpis.get(
                    "peak_power_kw"
                ),
                "total_assets": maintenance.get(
                    "total_assets"
                ),
                "maintenance_alerts": maintenance.get(
                    "total_alerts"
                ),
                "total_spaces": occupancy.get(
                    "total_spaces"
                ),
                "last_recorded_occupancy": occupancy.get(
                    "total_occupancy"
                ),
                "last_recorded_utilization_percent": (
                    occupancy.get("utilization_percent")
                ),
                "security_alerts": security.get(
                    "total_alerts"
                ),
                "security_severity_summary": security.get(
                    "severity_summary"
                ),
                "total_expenditure": cost_kpis.get(
                    "total_expenditure"
                ),
                "budget_utilization_percent": cost_kpis.get(
                    "budget_utilization_percent"
                ),
                "vendor_savings_opportunity": cost_kpis.get(
                    "vendor_savings_opportunity"
                ),
                "predicted_30_day_expenditure": cost_kpis.get(
                    "predicted_30_day_expenditure"
                ),
                "forecast_status": cost_kpis.get(
                    "forecast_status"
                ),
                "illustrative_portfolio_roi": cost_kpis.get(
                    "illustrative_portfolio_roi"
                ),
            },

            "data_quality": {
                "warning": data_quality_warning,
                "energy_telemetry": energy.get(
                    "telemetry"
                ),
                "stale_assets": (
                    stale_assets if maintenance else None
                ),
                "stale_spaces": (
                    stale_spaces if occupancy else None
                ),
                "note": (
                    "Agents use different observation windows. "
                    "Energy analysis ends at the latest telemetry; "
                    "maintenance and occupancy use latest readings; "
                    "security and cost use calendar-based periods."
                ),
            },

            "total_cross_agent_recommendations": len(
                recommendations
            ),

            "priority_summary": priority_summary,

            "cross_agent_recommendations": recommendations,

            "agent_results": results,

            "financial_note": (
                "The cost ledger is the authoritative expenditure "
                "source for this demonstration. Energy estimates "
                "must not be added again to operational expenditure. "
                "Potential savings may overlap."
            ),

            "requires_human_approval": True,

            "data_type": "DEMONSTRATION",
        }

    # ==========================================
    # CAMPUS-WIDE ORCHESTRATION
    # ==========================================

    def analyze_campus(self, days=30):

        facilities = self.db.scalars(
            select(Facility).order_by(Facility.id)
        ).all()

        summaries = []

        for facility in facilities:

            result = self.analyze_facility(
                facility.id,
                days,
            )

            summaries.append({
                "facility_id": result["facility_id"],
                "facility_name": result["facility_name"],
                "overall_status": result["overall_status"],
                "agent_summary": result["agent_summary"],
                "kpis": result["kpis"],
                "data_quality": result["data_quality"],
                "priority_summary": result["priority_summary"],
                "total_cross_agent_recommendations": result[
                    "total_cross_agent_recommendations"
                ],
                "cross_agent_recommendations": result[
                    "cross_agent_recommendations"
                ],
            })

        def aggregate(field):

            values = [
                row["kpis"].get(field)
                for row in summaries
            ]

            known = [
                value for value in values
                if value is not None
            ]

            return {
                "value": (
                    round(sum(known), 2)
                    if known else None
                ),
                "reporting_facilities": len(known),
                "total_facilities": len(summaries),
                "complete": (
                    bool(summaries)
                    and len(known) == len(summaries)
                ),
            }

        all_recommendations = [
            {
                **recommendation,
                "facility_id": row["facility_id"],
                "facility_name": row["facility_name"],
            }
            for row in summaries
            for recommendation in row[
                "cross_agent_recommendations"
            ]
        ]

        all_recommendations.sort(
            key=lambda row: PRIORITY_ORDER.get(
                row["priority"], 0
            ),
            reverse=True,
        )

        return {
            "analyzed_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "period_days": days,
            "total_facilities": len(summaries),

            "total_agent_executions": (
                len(summaries) * 5
            ),

            "successful_agent_executions": sum(
                row["agent_summary"]["available_agents"]
                for row in summaries
            ),

            "facilities_requiring_attention": sum(
                row["overall_status"] == "ATTENTION_REQUIRED"
                for row in summaries
            ),

            "facilities_with_partial_analysis": sum(
                row["overall_status"] == "PARTIAL_ANALYSIS"
                for row in summaries
            ),

            "facilities_with_data_quality_warnings": sum(
                row["data_quality"]["warning"]
                for row in summaries
            ),

            "campus_kpis": {
                "total_energy_consumption_kwh": aggregate(
                    "energy_consumption_kwh"
                ),
                "total_estimated_energy_cost": aggregate(
                    "estimated_energy_cost"
                ),
                "total_assets": aggregate(
                    "total_assets"
                ),
                "total_maintenance_alerts": aggregate(
                    "maintenance_alerts"
                ),
                "total_spaces": aggregate(
                    "total_spaces"
                ),
                "last_recorded_occupancy": aggregate(
                    "last_recorded_occupancy"
                ),
                "total_security_alerts": aggregate(
                    "security_alerts"
                ),
                "total_operational_expenditure": aggregate(
                    "total_expenditure"
                ),
                "vendor_savings_opportunity": aggregate(
                    "vendor_savings_opportunity"
                ),
                "predicted_30_day_expenditure": aggregate(
                    "predicted_30_day_expenditure"
                ),
            },

            "total_cross_agent_recommendations": len(
                all_recommendations
            ),

            "priority_summary": {
                priority: sum(
                    row["priority"] == priority
                    for row in all_recommendations
                )
                for priority in PRIORITY_ORDER
            },

            "facilities": summaries,

            "cross_agent_recommendations": (
                all_recommendations
            ),

            "financial_note": (
                "Campus totals may contain incomplete data coverage. "
                "Vendor savings are illustrative, not validated "
                "or realized financial benefits."
            ),

            "data_type": "DEMONSTRATION",
        }