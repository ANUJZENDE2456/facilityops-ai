const API_BASE_URL =
    import.meta.env.VITE_API_URL ||
    'http://127.0.0.1:8000/api/v1';

async function request(
    path,
    { params = {}, method = 'GET', body } = {}
) {
    const query = new URLSearchParams(params).toString();

    const response = await fetch(
        `${API_BASE_URL}/occupancy/${path}${query ? `?${query}` : ''}`,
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
                : `Request failed: ${response.status}`
        );
    }

    return response.json();
}

export function getFacilityAnalysis(facilityId) {
    return request(`facilities/${facilityId}/analyze`);
}

export function getSpaceAnalysis(spaceId) {
    return request(`spaces/${spaceId}/analyze`);
}

export function getUtilization(facilityId, days = 30) {
    return request(`facilities/${facilityId}/utilization`, {
        params: { days },
    });
}

export function getHeatmap(facilityId, days = 30) {
    return request(`facilities/${facilityId}/heatmap`, {
        params: { days },
    });
}

export function getRecommendations(facilityId, days = 30) {
    return request(`facilities/${facilityId}/recommendations`, {
        params: { days },
    });
}

export function getAlerts(facilityId) {
    return request(`facilities/${facilityId}/alerts`);
}

export function generateAlerts(facilityId) {
    return request(`facilities/${facilityId}/alerts/generate`, {
        method: 'POST',
    });
}

export function resolveAlert(alertId) {
    return request(`alerts/${alertId}/resolve`, {
        method: 'PATCH',
    });
}

export function getForecast(facilityId) {
    return request(`facilities/${facilityId}/forecast`);
}

export function askAgent(facilityId, question) {
    return request(`facilities/${facilityId}/ask`, {
        method: 'POST',
        body: { question },
    });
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