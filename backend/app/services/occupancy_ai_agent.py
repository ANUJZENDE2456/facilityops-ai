import json

import httpx

from app.config import settings
from app.services import ai_agent


SYSTEM = (
    "You are the Occupancy AI Agent of an enterprise "
    "facility operations platform. "
    "Answer ONLY using the supplied occupancy JSON data. "
    "Analyze room occupancy, space utilization, overcrowding, "
    "historical alerts, workspace allocation and ML forecasts. "
    "Distinguish historical alerts from current overcrowding. "
    "Distinguish observed occupancy from predicted occupancy. "
    "Do not treat stale telemetry as live occupancy. "
    "All occupancy data is synthetic demonstration data. "
    "Never invent occupancy counts or guarantee forecasts. "
    "Provide concise answers with specific space names, "
    "utilization percentages and practical recommendations. "
    "If the data does not contain the answer, say so."
)


def build_context(
    analysis,
    utilization,
    recommendations,
    alerts,
    forecast=None,
):

    return {
        "facility_id": analysis.get("facility_id"),
        "facility_name": analysis.get("facility_name"),
        "current_occupancy": analysis,
        "historical_utilization": utilization,
        "recommendations": recommendations.get(
            "recommendations", []
        ),
        "historical_alerts": {
            "total_alerts": alerts.get("total_alerts", 0),
            "open_alerts": alerts.get("open_alerts", 0),
            "resolved_alerts": alerts.get("resolved_alerts", 0),
            "recent_alerts": alerts.get("alerts", [])[:10],
        },
        "forecast": forecast,
    }


def ask_gemini(question, context):

    key = settings.GOOGLE_API_KEY

    if not ai_agent._has(key):
        return None

    prompt = (
        f"Occupancy facility data (JSON):\n"
        f"{json.dumps(context, default=str)}\n\n"
        f"Question: {question}"
    )

    for model in ai_agent._gemini_candidates(key):

        try:

            response = httpx.post(
                f"{ai_agent.GEMINI_BASE}/models/"
                f"{model}:generateContent",
                headers={
                    "x-goog-api-key": key,
                    "content-type": "application/json",
                },
                json={
                    "systemInstruction": {
                        "parts": [{"text": SYSTEM}]
                    },
                    "contents": [
                        {
                            "role": "user",
                            "parts": [{"text": prompt}],
                        }
                    ],
                    "generationConfig": {
                        "temperature": 0.3,
                        "maxOutputTokens": 2048,
                    },
                },
                timeout=30,
            )

            response.raise_for_status()

            parts = (
                response.json()["candidates"][0]
                .get("content", {})
                .get("parts", [])
            )

            text = "".join(
                part.get("text", "")
                for part in parts
                if not part.get("thought", False)
            ).strip()

            if text:
                return text

        except Exception:
            continue

    return None


def rules_fallback(question, context):

    q = question.lower()

    current = context["current_occupancy"]
    historical = context["historical_utilization"]
    alerts = context["historical_alerts"]
    recommendations = context["recommendations"]

    if any(w in q for w in (
        "forecast", "predict", "tomorrow", "next 24"
    )):

        forecast = context.get("forecast") or {}
        predictions = forecast.get("forecasts", [])

        if not predictions:
            return "Occupancy forecast data is unavailable."

        peak = max(
            predictions,
            key=lambda x: x["predicted_utilization"],
        )

        return (
            f"Generated {len(predictions)} hourly space forecasts. "
            f"The highest predicted space utilization is "
            f"{peak['predicted_utilization']}% in "
            f"{peak.get('space_name', peak['space_id'])} "
            f"at {peak['recorded_at']}. "
            "These are estimates, not guaranteed occupancy levels."
        )

    if any(w in q for w in (
        "underutil", "unused", "empty", "low utilization"
    )):

        spaces = [
            s for s in historical.get("spaces", [])
            if s["classification"] == "UNDERUTILIZED"
        ]

        if not spaces:
            return "No historically underutilized spaces identified."

        return "\n".join(
            f"- {s['space_name']}: "
            f"{s['business_hours_utilization']}% average "
            f"business-hours utilization. Review allocation."
            for s in spaces
        )

    if any(w in q for w in (
        "recommend", "optimize", "improve", "allocation"
    )):

        if not recommendations:
            return "No optimization recommendations available."

        return "\n".join(
            f"- [{r['priority']}] {r['recommendation']}"
            for r in recommendations[:5]
        )

    if any(w in q for w in (
        "overcrowd", "alert", "risk"
    )):

        spaces = sorted(
            historical.get("spaces", []),
            key=lambda s: s["overcrowding_readings"],
            reverse=True,
        )

        lines = [
            f"Latest snapshot overcrowded spaces: "
            f"{current.get('overcrowded_spaces', 0)}.",
            f"Historical overcrowding readings: "
            f"{historical.get('total_overcrowding_readings', 0)}.",
            f"Unresolved historical alerts: "
            f"{alerts['open_alerts']}.",
        ]

        for space in spaces[:3]:
            if space["overcrowding_readings"] > 0:
                lines.append(
                    f"- {space['space_name']}: "
                    f"{space['overcrowding_readings']} "
                    "historical overcrowding readings."
                )

        return "\n".join(lines)

    stale = sum(
        s["status"] == "STALE_TELEMETRY"
        for s in current.get("spaces", [])
    )

    return (
        f"{context['facility_name']} has "
        f"{current.get('total_spaces', 0)} spaces. "
        f"Latest recorded occupancy is "
        f"{current.get('total_occupancy', 0)} people "
        f"against a monitored capacity of "
        f"{current.get('total_capacity', 0)}. "
        f"Recorded utilization is "
        f"{current.get('utilization_percent', 0)}%. "
        f"Historical business-hours utilization is "
        f"{historical.get('business_hours_utilization')}%. "
        f"Spaces with stale telemetry: {stale}."
    )


def answer(question, context):

    text = ask_gemini(question, context)

    if text:
        return {
            "answer": text,
            "mode": "gemini",
        }

    return {
        "answer": rules_fallback(question, context),
        "mode": "rules",
    }