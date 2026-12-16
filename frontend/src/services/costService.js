const API_BASE_URL =
    import.meta.env.VITE_API_URL ||
    "http://127.0.0.1:8000/api/v1";

async function request(
    path,
    { params = {}, method = "GET", body } = {}
) {
    const filteredParams = Object.fromEntries(
        Object.entries(params).filter(
            ([, value]) =>
                value !== undefined &&
                value !== null &&
                value !== ""
        )
    );

    const query = new URLSearchParams(
        filteredParams
    ).toString();

    const response = await fetch(
        `${API_BASE_URL}/cost/${path}${query ? `?${query}` : ""}`,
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

        const detail = error.detail;

        throw new Error(
            typeof detail === "string"
                ? detail
                : Array.isArray(detail)
                    ? detail.map((item) => item.msg).join(", ")
                    : `Request failed: ${response.status}`
        );
    }

    return response.json();
}


// ========================================
// COST OVERVIEW
// ========================================

export function getFacilityAnalysis(
    facilityId,
    days = 30
) {
    return request(
        `facilities/${facilityId}/analyze`,
        { params: { days } }
    );
}


// ========================================
// EXPENDITURE ANALYTICS
// ========================================

export function getExpenditure(
    facilityId,
    days = 30
) {
    return request(
        `facilities/${facilityId}/expenditure`,
        { params: { days } }
    );
}

export function getMonthlyTrends(
    facilityId,
    months = 12
) {
    return request(
        `facilities/${facilityId}/monthly-trends`,
        { params: { months } }
    );
}


// ========================================
// BUDGET COMPLIANCE
// ========================================

export function getBudgetCompliance(
    facilityId,
    year,
    month
) {
    return request(
        `facilities/${facilityId}/budget`,
        { params: { year, month } }
    );
}


// ========================================
// VENDOR MANAGEMENT
// ========================================

export function getVendors(facilityId) {
    return request(
        `facilities/${facilityId}/vendors`
    );
}

export function getVendorExpenditure(
    facilityId,
    startDate,
    endDate
) {
    return request(
        `facilities/${facilityId}/vendor-expenditure`,
        {
            params: {
                start_date: startDate,
                end_date: endDate,
            },
        }
    );
}


// ========================================
// MACHINE LEARNING
// ========================================

export function getAnomalies(
    facilityId,
    days = 30
) {
    return request(
        `facilities/${facilityId}/anomalies`,
        { params: { days } }
    );
}

export function getForecast(
    facilityId,
    days = 30
) {
    return request(
        `facilities/${facilityId}/forecast`,
        { params: { days } }
    );
}


// ========================================
// ROI ANALYTICS
// ========================================

export function getROI(facilityId) {
    return request(
        `facilities/${facilityId}/roi`
    );
}

export function getInvestmentDetails(
    investmentId
) {
    return request(
        `investments/${investmentId}`
    );
}


// ========================================
// RECOMMENDATION MANAGEMENT
// ========================================

export function getRecommendations(
    facilityId,
    filters = {}
) {
    return request(
        `facilities/${facilityId}/recommendations`,
        { params: filters }
    );
}

export function generateRecommendations(
    facilityId,
    days = 30
) {
    return request(
        `facilities/${facilityId}/recommendations/generate`,
        {
            method: "POST",
            params: { days },
        }
    );
}

export function getRecommendationDetails(
    recommendationId
) {
    return request(
        `recommendations/${recommendationId}`
    );
}

export function updateRecommendationStatus(
    recommendationId,
    status,
    notes
) {
    return request(
        `recommendations/${recommendationId}/status`,
        {
            method: "PATCH",
            body: {
                status,
                notes,
            },
        }
    );
}


// ========================================
// COST AI AGENT
// ========================================

export function askAgent(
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