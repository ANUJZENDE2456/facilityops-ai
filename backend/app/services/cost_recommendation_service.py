from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import Facility, CostRecommendation
from app.agents.cost_agent import CostAgent


ALLOWED_TRANSITIONS = {
    "PROPOSED": {
        "APPROVED",
        "REJECTED",
    },
    "APPROVED": {
        "IN_PROGRESS",
    },
    "IN_PROGRESS": {
        "IMPLEMENTED",
    },
    "IMPLEMENTED": set(),
    "REJECTED": set(),
}


PRIORITY_ORDER = {
    "CRITICAL": 4,
    "HIGH": 3,
    "MEDIUM": 2,
    "LOW": 1,
}


class CostRecommendationService:

    def __init__(self, db: Session):
        self.db = db

    def get_facility(self, facility_id):
        facility = self.db.get(
            Facility,
            facility_id,
        )

        if facility is None:
            raise ValueError("Facility not found")

        return facility

    @staticmethod
    def serialize(row):
        return {
            "recommendation_id": row.id,
            "facility_id": row.facility_id,
            "recommendation_key": (
                row.recommendation_key
            ),
            "category": row.category,
            "title": row.title,
            "description": row.description,
            "priority": row.priority,
            "estimated_monthly_savings": float(
                row.estimated_monthly_savings
            ),
            "implementation_cost": float(
                row.implementation_cost
            ),
            "currency": row.currency,
            "source_agent": row.source_agent,
            "evidence": row.evidence,
            "status": row.status,
            "requires_approval": (
                row.status == "PROPOSED"
            ),
            "created_at": (
                row.created_at.isoformat()
                if row.created_at
                else None
            ),
            "resolved_at": (
                row.resolved_at.isoformat()
                if row.resolved_at
                else None
            ),
        }

    def generate_recommendations(
        self,
        facility_id,
        days=30,
    ):
        facility = self.get_facility(
            facility_id
        )

        agent = CostAgent(self.db)

        analysis = agent.analyze_facility(
            facility_id,
            days=days,
        )

        candidates = analysis[
            "recommendations"
        ]

        created = 0
        duplicates = 0

        try:
            for row in candidates:

                statement = (
                    insert(CostRecommendation)
                    .values(
                        facility_id=facility_id,
                        recommendation_key=(
                            row["recommendation_key"]
                        ),
                        category=row["category"],
                        title=row["title"],
                        description=row["description"],
                        priority=row["priority"],
                        estimated_monthly_savings=(
                            Decimal(
                                str(
                                    row[
                                        "estimated_monthly_savings"
                                    ]
                                )
                            )
                        ),
                        implementation_cost=(
                            Decimal(
                                str(
                                    row[
                                        "implementation_cost"
                                    ]
                                )
                            )
                        ),
                        currency="INR",
                        source_agent=row["source_agent"],
                        evidence=row["evidence"],
                        status="PROPOSED",
                    )
                    .on_conflict_do_nothing(
                        index_elements=[
                            "facility_id",
                            "recommendation_key",
                        ]
                    )
                    .returning(
                        CostRecommendation.id
                    )
                )

                recommendation_id = (
                    self.db.execute(
                        statement
                    ).scalar_one_or_none()
                )

                if recommendation_id is None:
                    duplicates += 1

                else:
                    created += 1

            self.db.commit()

        except Exception:
            self.db.rollback()
            raise

        return {
            "facility_id": facility.id,
            "facility_name": facility.name,
            "generated_candidates": len(
                candidates
            ),
            "created_recommendations": created,
            "duplicate_recommendations": duplicates,
            "status": "SUCCESS",
        }

    def get_recommendations(
        self,
        facility_id,
        status=None,
        priority=None,
        category=None,
    ):
        facility = self.get_facility(
            facility_id
        )

        rows = self.db.scalars(
            select(CostRecommendation)
            .where(
                CostRecommendation.facility_id
                == facility_id,
                CostRecommendation.currency
                == "INR",
            )
            .order_by(
                CostRecommendation.created_at.desc(),
                CostRecommendation.id.desc(),
            )
        ).all()

        status_summary = defaultdict(int)
        priority_summary = defaultdict(int)

        for row in rows:
            status_summary[row.status] += 1
            priority_summary[row.priority] += 1

        filtered = [
            row for row in rows
            if (
                status is None
                or row.status == status.upper()
            )
            and (
                priority is None
                or row.priority == priority.upper()
            )
            and (
                category is None
                or row.category == category.upper()
            )
        ]

        results = [
            self.serialize(row)
            for row in filtered
        ]

        results.sort(
            key=lambda row: PRIORITY_ORDER.get(
                row["priority"],
                0,
            ),
            reverse=True,
        )

        return {
            "facility_id": facility.id,
            "facility_name": facility.name,
            "currency": "INR",
            "total_recommendations": len(rows),
            "filtered_recommendations": len(results),
            "proposed": status_summary["PROPOSED"],
            "approved": status_summary["APPROVED"],
            "in_progress": status_summary["IN_PROGRESS"],
            "implemented": status_summary["IMPLEMENTED"],
            "rejected": status_summary["REJECTED"],
            "status_summary": dict(status_summary),
            "priority_summary": dict(priority_summary),
            "savings_note": (
                "Individual savings estimates may overlap. "
                "Do not sum them without validation."
            ),
            "recommendations": results,
        }

    def get_recommendation(
        self,
        recommendation_id,
    ):
        row = self.db.get(
            CostRecommendation,
            recommendation_id,
        )

        if row is None:
            raise ValueError(
                "Recommendation not found"
            )

        return self.serialize(row)

    def update_status(
        self,
        recommendation_id,
        new_status,
        notes=None,
    ):
        new_status = new_status.strip().upper()

        try:
            row = self.db.scalar(
                select(CostRecommendation)
                .where(
                    CostRecommendation.id
                    == recommendation_id
                )
                .with_for_update()
            )

            if row is None:
                raise ValueError(
                    "Recommendation not found"
                )

            old_status = row.status

            if new_status == old_status:
                result = self.serialize(row)
                self.db.commit()
                return result

            allowed = ALLOWED_TRANSITIONS.get(
                old_status,
                set(),
            )

            if new_status not in allowed:
                raise ValueError(
                    f"Invalid status transition: "
                    f"{old_status} -> {new_status}"
                )

            if not notes or not notes.strip():
                raise ValueError(
                    "Decision notes are required"
                )

            now = datetime.now(timezone.utc)

            evidence = dict(
                row.evidence or {}
            )

            history = list(
                evidence.get("status_history", [])
            )

            history.append({
                "previous_status": old_status,
                "new_status": new_status,
                "notes": notes.strip(),
                "updated_at": now.isoformat(),
            })

            evidence["status_history"] = history

            row.evidence = evidence
            row.status = new_status

            if new_status in {
                "IMPLEMENTED",
                "REJECTED",
            }:
                row.resolved_at = now

            self.db.commit()
            self.db.refresh(row)

            return self.serialize(row)

        except Exception:
            self.db.rollback()
            raise