const API_BASE_URL =
    import.meta.env.VITE_API_URL ||
    'http://127.0.0.1:8000/api/v1';

async function request(
    path,
    { params = {}, method = 'GET', body } = {}
) {
    const query = new URLSearchParams(
        Object.entries(params).filter(
            ([, value]) =>
                value !== undefined &&
                value !== null &&
                value !== ''
        )
    ).toString();

    const response = await fetch(
        `${API_BASE_URL}/security/${path}${query ? `?${query}` : ''}`,
        {
            method,
            headers: body
                ? { 'Content-Type': 'application/json' }
                : undefined,
            body: body ? JSON.stringify(body) : undefined,
        }
    );

    if (!response.ok) {
        const error = await response.json().catch(() => ({}));

        throw new Error(
            typeof error.detail === 'string'
                ? error.detail
                : `Security API request failed: ${response.status}`
        );
    }

    return response.json();
}


// Security overview

export function getFacilityAnalysis(facilityId, days = 30) {
    return request(`facilities/${facilityId}/analyze`, {
        params: { days },
    });
}


// Access control

export function getAccessAnalytics(facilityId, days = 30) {
    return request(`facilities/${facilityId}/access`, {
        params: { days },
    });
}


// CCTV monitoring

export function getCCTVAnalytics(facilityId, days = 30) {
    return request(`facilities/${facilityId}/cctv`, {
        params: { days },
    });
}


// Visitor management

export function getVisitorAnalytics(facilityId, days = 30) {
    return request(`facilities/${facilityId}/visitors`, {
        params: { days },
    });
}


export function getVisitorMovement(facilityId, visitorCode) {
    return request(
        `facilities/${facilityId}/visitors/${encodeURIComponent(visitorCode)}/movement`
    );
}


// Security alerts

export function getAlerts(facilityId, filters = {}) {
    return request(`facilities/${facilityId}/alerts`, {
        params: filters,
    });
}


export function generateAlerts(facilityId, days = 90) {
    return request(
        `facilities/${facilityId}/alerts/generate`,
        {
            method: 'POST',
            params: { days },
        }
    );
}


export function getAlertDetails(alertId) {
    return request(`alerts/${alertId}`);
}


// Incident investigation

export function updateAlertStatus(
    alertId,
    status,
    investigationNotes = ''
) {
    return request(`alerts/${alertId}/status`, {
        method: 'PATCH',
        body: {
            status,
            investigation_notes: investigationNotes,
        },
    });
}


// Gemini Security AI Agent

export function askAgent(facilityId, question, days = 30) {
    return request(`facilities/${facilityId}/ask`, {
        method: 'POST',
        params: { days },
        body: { question },
    });
}