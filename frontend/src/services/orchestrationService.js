const API_BASE_URL =
    import.meta.env.VITE_API_URL ||
    "http://127.0.0.1:8000/api/v1";

async function request(
    path,
    { params = {}, method = "GET", body } = {}
) {
    const query = new URLSearchParams(
        Object.entries(params).filter(
            ([, value]) =>
                value !== undefined &&
                value !== null &&
                value !== ""
        )
    ).toString();

    const response = await fetch(
        `${API_BASE_URL}/orchestration/${path}${query ? `?${query}` : ""
        }`,
        {
            method,
            headers: body
                ? { "Content-Type": "application/json" }
                : undefined,
            body: body ? JSON.stringify(body) : undefined,
        }
    );

    if (!response.ok) {
        const error = await response.json().catch(() => ({}));

        const message =
            typeof error.detail === "string"
                ? error.detail
                : Array.isArray(error.detail)
                    ? error.detail
                        .map((item) => item.msg)
                        .join(", ")
                    : `Request failed (${response.status})`;

        throw new Error(message);
    }

    return response.json();
}


// ==========================================
// CAMPUS INTELLIGENCE
// ==========================================

export function getCampusAnalysis(days = 30) {
    return request("campus/analyze", {
        params: { days },
    });
}


export function getCampusRecommendations(days = 30) {
    return request("campus/recommendations", {
        params: { days },
    });
}


// ==========================================
// FACILITY INTELLIGENCE
// ==========================================

export function getFacilityAnalysis(facilityId, days = 30) {
    return request(
        `facilities/${facilityId}/analyze`,
        {
            params: { days },
        }
    );
}


export function getFacilityRecommendations(
    facilityId,
    days = 30
) {
    return request(
        `facilities/${facilityId}/recommendations`,
        {
            params: { days },
        }
    );
}


// ==========================================
// CENTRAL AI ASSISTANT
// ==========================================

export function askCampusAgent(question, days = 30) {
    return request("campus/ask", {
        method: "POST",
        params: { days },
        body: { question },
    });
}


export function askFacilityAgent(
    facilityId,
    question,
    days = 30
) {
    return request(
        `facilities/${facilityId}/ask`,
        {
            method: "POST",
            params: { days },
            body: { question },
        }
    );
}
export function downloadCampusReport(days = 30) {
    window.open(
        `${API_BASE_URL}/reports/campus/pdf?days=${days}`,
        "_blank",
        "noopener,noreferrer"
    );
}

export function downloadFacilityReport(facilityId, days = 30) {
    window.open(
        `${API_BASE_URL}/reports/facilities/${facilityId}/pdf?days=${days}`,
        "_blank",
        "noopener,noreferrer"
    );
}