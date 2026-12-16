from io import BytesIO
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
)

from app.agents.orchestrator import FacilityOrchestrator


NAVY = colors.HexColor("#0f172a")
BLUE = colors.HexColor("#1d4ed8")
GRAY = colors.HexColor("#64748b")
LIGHT = colors.HexColor("#f1f5f9")


def format_value(value, financial=False):

    if value is None:
        return "Unavailable"

    if isinstance(value, bool):
        return "Yes" if value else "No"

    if isinstance(value, (int, float)):
        return (
            f"INR {value:,.2f}"
            if financial
            else f"{value:,.2f}".removesuffix(".00")
        )

    return str(value).replace("_", " ")


class ReportService:

    def __init__(self, db):

        self.db = db
        self.orchestrator = FacilityOrchestrator(db)

        self.styles = getSampleStyleSheet()

        self.styles.add(ParagraphStyle(
            name="ReportTitle",
            fontName="Helvetica-Bold",
            fontSize=24,
            leading=29,
            textColor=NAVY,
            spaceAfter=16,
        ))

        self.styles.add(ParagraphStyle(
            name="SectionTitle",
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=19,
            textColor=BLUE,
            spaceBefore=18,
            spaceAfter=10,
        ))

        self.styles.add(ParagraphStyle(
            name="ReportBody",
            fontName="Helvetica",
            fontSize=10,
            leading=15,
            textColor=NAVY,
            spaceAfter=8,
        ))

        self.styles.add(ParagraphStyle(
            name="TableText",
            fontSize=9,
            leading=12,
            textColor=NAVY,
        ))

        self.styles.add(ParagraphStyle(
            name="TableHeader",
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=12,
            textColor=colors.white,
        ))

    def paragraph(self, text, style="ReportBody"):

        text = str(text).replace("₹", "INR ")

        return Paragraph(
            escape(text).replace("\n", "<br/>"),
            self.styles[style],
        )

    def table(self, headers, rows, widths):

        data = [
            [
                self.paragraph(h, "TableHeader")
                for h in headers
            ]
        ]

        data.extend([
            [
                self.paragraph(value, "TableText")
                for value in row
            ]
            for row in rows
        ])

        table = Table(
            data,
            colWidths=widths,
            repeatRows=1,
            hAlign="LEFT",
        )

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, LIGHT]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("LINEBELOW", (0, 0), (-1, 0), 1, BLUE),
        ]))

        return table

    def section(self, story, title):

        story.append(
            self.paragraph(title, "SectionTitle")
        )

    def page_footer(self, canvas, doc):

        width, height = A4

        canvas.saveState()

        canvas.setStrokeColor(BLUE)
        canvas.setLineWidth(1)
        canvas.line(36, height - 35, width - 36, height - 35)

        canvas.setFont("Helvetica-Bold", 9)
        canvas.setFillColor(NAVY)
        canvas.drawString(
            36, height - 25, "FACILITYOPS AI"
        )

        canvas.setStrokeColor(colors.lightgrey)
        canvas.line(36, 38, width - 36, 38)

        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(GRAY)

        canvas.drawString(
            36, 25,
            "FacilityOps AI | Demonstration Management Report"
        )

        canvas.drawRightString(
            width - 36, 25,
            f"Page {doc.page}"
        )

        canvas.restoreState()

    def add_kpis(self, story, kpis, campus=False):

        rows = []

        for key, item in kpis.items():

            financial = any(
                term in key
                for term in (
                    "cost",
                    "expenditure",
                    "savings",
                    "investment",
                )
            )

            if campus:

                if not isinstance(item, dict):
                    continue

                value = item.get("value")

                coverage = (
                    f"{item.get('reporting_facilities', 0)}/"
                    f"{item.get('total_facilities', 0)}"
                )

                rows.append([
                    key.replace("_", " ").title(),
                    format_value(value, financial),
                    coverage,
                ])

            else:

                if isinstance(item, (dict, list)):
                    continue

                rows.append([
                    key.replace("_", " ").title(),
                    format_value(item, financial),
                ])

        if not rows:
            story.append(
                self.paragraph("No KPI data available.")
            )
            return

        if campus:

            story.append(self.table(
                ["Key Performance Indicator", "Value", "Coverage"],
                rows,
                [245, 175, 90],
            ))

        else:

            story.append(self.table(
                ["Key Performance Indicator", "Value"],
                rows,
                [300, 210],
            ))

    def add_agents(self, story, facilities):

        rows = []

        for facility in facilities:

            summary = facility.get("agent_summary", {})

            for agent in summary.get("agents", []):

                rows.append([
                    facility.get("facility_name", ""),
                    str(agent.get("agent", "")).upper(),
                    agent.get("status", "Unavailable"),
                    format_value(
                        agent.get("execution_seconds")
                    ),
                ])

        if rows:

            story.append(self.table(
                ["Facility", "Agent", "Status", "Time (s)"],
                rows,
                [185, 115, 125, 85],
            ))

        else:

            story.append(
                self.paragraph(
                    "Detailed agent execution data unavailable."
                )
            )

    def add_recommendations(self, story, recommendations):

        if not recommendations:

            story.append(
                self.paragraph("No recommendations available.")
            )

            return

        priority_order = {
            "CRITICAL": 0,
            "HIGH": 1,
            "MEDIUM": 2,
            "LOW": 3,
        }

        recommendations = sorted(
            recommendations,
            key=lambda row: priority_order.get(
                row.get("priority"), 4
            ),
        )

        for index, item in enumerate(recommendations, 1):

            agents = ", ".join(
                item.get("source_agents", [])
            )

            story.append(KeepTogether([
                self.paragraph(
                    f"{index}. {item.get('title', 'Recommendation')}",
                    "Heading3",
                ),
                self.paragraph(
                    f"Priority: {item.get('priority', 'Unknown')}"
                ),
                self.paragraph(
                    f"Facility: {item.get('facility_name', 'Selected facility')}"
                ),
                self.paragraph(f"Connected agents: {agents}"),
                self.paragraph(item.get("description", "")),
                self.paragraph(
                    "Recommended action: "
                    + item.get("recommended_action", "")
                ),
                self.paragraph("Human approval required."),
                Spacer(1, 10),
            ]))

    def generate(self, facility_id=None, days=30):

        campus = facility_id is None

        if campus:

            result = self.orchestrator.analyze_campus(days)
            facilities = result.get("facilities", [])
            title = "Campus Intelligence Report"

        else:

            result = self.orchestrator.analyze_facility(
                facility_id, days
            )

            facilities = [result]
            title = "Facility Intelligence Report"

        buffer = BytesIO()

        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=36,
            leftMargin=36,
            topMargin=52,
            bottomMargin=52,
            title=title,
            author="FacilityOps AI",
        )

        story = []

        story.append(
            self.paragraph(title, "ReportTitle")
        )

        story.append(self.paragraph(
            "Scope: "
            + (
                "All facilities"
                if campus
                else result.get("facility_name", "")
            )
        ))

        story.append(self.paragraph(
            f"Requested analysis period: {days} days"
        ))

        story.append(self.paragraph(
            "Generated: "
            + datetime.now(timezone.utc).strftime(
                "%d %B %Y, %H:%M UTC"
            )
        ))

        story.append(self.paragraph(
            "DEMONSTRATION DATA - FOR MANAGEMENT REVIEW"
        ))

        self.section(story, "01. Executive Summary")

        if campus:

            rows = [
                ["Total facilities",
                 result.get("total_facilities", 0)],
                ["Successful agent executions",
                 result.get("successful_agent_executions", 0)],
                ["Total agent executions",
                 result.get("total_agent_executions", 0)],
                ["Facilities requiring attention",
                 result.get("facilities_requiring_attention", 0)],
                ["Facilities with data quality warnings",
                 result.get("facilities_with_data_quality_warnings", 0)],
                ["Cross-agent recommendations",
                 result.get("total_cross_agent_recommendations", 0)],
            ]

        else:

            rows = [
                ["Facility", result.get("facility_name")],
                ["Overall status", result.get("overall_status")],
                ["Available agents",
                 result.get("agent_summary", {}).get(
                     "available_agents"
                 )],
                ["Cross-agent recommendations",
                 result.get("total_cross_agent_recommendations")],
            ]

        story.append(self.table(
            ["Management Indicator", "Result"],
            rows,
            [330, 180],
        ))

        self.section(story, "02. Operational and Financial KPIs")

        self.add_kpis(
            story,
            result.get(
                "campus_kpis" if campus else "kpis", {}
            ),
            campus=campus,
        )

        self.section(story, "03. Facility Performance")

        rows = []

        for facility in facilities:

            k = facility.get("kpis", {})

            rows.append([
                facility.get("facility_name", ""),
                facility.get("overall_status", ""),
                format_value(k.get("total_expenditure"), True),
                format_value(
                    k.get("predicted_30_day_expenditure"), True
                ),
                format_value(k.get("forecast_status")),
            ])

        if rows:

            story.append(self.table(
                [
                    "Facility",
                    "Status",
                    "Expenditure",
                    "30-Day Forecast",
                    "Forecast Status",
                ],
                rows,
                [110, 95, 105, 105, 95],
            ))

        self.section(story, "04. Agent Execution Monitoring")

        self.add_agents(story, facilities)

        self.section(story, "05. Cross-Agent Recommendations")

        self.add_recommendations(
            story,
            result.get("cross_agent_recommendations", []),
        )

        self.section(story, "06. Data Quality and Limitations")

        for facility in facilities:

            quality = facility.get("data_quality", {})

            story.append(self.paragraph(
                facility.get("facility_name", ""),
                "Heading3",
            ))

            if quality:

                quality_rows = [
                    [
                        key.replace("_", " ").title(),
                        format_value(value),
                    ]
                    for key, value in quality.items()
                    if not isinstance(value, (dict, list))
                ]

                if quality_rows:

                    story.append(self.table(
                        ["Data Quality Indicator", "Result"],
                        quality_rows,
                        [220, 290],
                    ))

                energy = quality.get("energy_telemetry", {})

                if energy:

                    story.append(self.paragraph(
                        "Energy telemetry status: "
                        + format_value(energy.get("status"))
                    ))

                    story.append(self.paragraph(
                        "Energy telemetry age (hours): "
                        + format_value(energy.get("age_hours"))
                    ))

        limitations = [
            "All operational and financial data belongs to a demonstration environment.",
            "Historical telemetry must not be interpreted as live sensor observations.",
            "Energy aggregation has not been independently validated for overlapping meters.",
            "Energy cost estimates must not be added again to recorded operational expenditure.",
            "Forecasts are estimates and may rely on stale historical data.",
            "Vendor savings and ROI projections are illustrative, not realized financial benefits.",
            "Agent execution availability does not establish continuous sensor connectivity.",
            "All operational recommendations require human review and approval.",
        ]

        for text in limitations:

            story.append(self.paragraph("- " + text))

        doc.build(
            story,
            onFirstPage=self.page_footer,
            onLaterPages=self.page_footer,
        )

        buffer.seek(0)

        return buffer