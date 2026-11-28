import React, { useEffect, useState } from 'react';

import {
    ResponsiveContainer,
    CartesianGrid,
    XAxis,
    YAxis,
    Tooltip,
    Legend,
    BarChart,
    Bar,
    LineChart,
    Line,
    PieChart,
    Pie,
    Cell,
} from 'recharts';

import * as security from '../services/securityService';

import './SecurityDashboard.css';
import ReactMarkdown from 'react-markdown';

const TABS = [
    'Overview',
    'Access Control',
    'CCTV Monitoring',
    'Visitor Management',
    'Security Alerts',
    'Incident Investigation',
    'AI Security Agent',
];

const COLORS = {
    CRITICAL: '#ef4444',
    HIGH: '#f97316',
    MEDIUM: '#eab308',
    LOW: '#22c55e',
};

const CHART_COLORS = [
    '#6366f1',
    '#06b6d4',
    '#f97316',
    '#22c55e',
    '#ec4899',
    '#eab308',
    '#8b5cf6',
];

const formatDate = (value) =>
    value
        ? new Date(value).toLocaleString('en-IN', {
            timeZone: 'Asia/Kolkata',
        })
        : '—';

const formatNumber = (value) =>
    Number(value || 0).toLocaleString('en-IN');

function useLoad(loader, dependencies) {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');

    useEffect(() => {
        let active = true;

        setLoading(true);
        setError('');
        setData(null);

        Promise.resolve()
            .then(loader)
            .then((result) => {
                if (active) setData(result);
            })
            .catch((err) => {
                if (active) setError(err.message);
            })
            .finally(() => {
                if (active) setLoading(false);
            });

        return () => {
            active = false;
        };
    }, dependencies);

    return { data, loading, error };
}

function LoadingState({ loading, error }) {
    if (loading) {
        return (
            <div className="sec-notice">
                Loading security intelligence...
            </div>
        );
    }

    if (error) {
        return (
            <div className="sec-error">{error}</div>
        );
    }

    return null;
}

function KPI({ label, value, color, subtitle }) {
    return (
        <div className="sec-kpi">
            <span>{label}</span>

            <strong style={{ color }}>
                {value}
            </strong>

            {subtitle && <small>{subtitle}</small>}
        </div>
    );
}

function Panel({ title, children }) {
    return (
        <section className="sec-panel">
            <h3>{title}</h3>
            {children}
        </section>
    );
}

function Badge({ value }) {
    return (
        <span
            className={`sec-badge sec-${String(value)
                .toLowerCase()
                .replaceAll('_', '-')}`}
        >
            {String(value).replaceAll('_', ' ')}
        </span>
    );
}

function Table({ headers, rows }) {
    return (
        <div className="sec-table-wrap">
            <table className="sec-table">
                <thead>
                    <tr>
                        {headers.map((header) => (
                            <th key={header}>{header}</th>
                        ))}
                    </tr>
                </thead>

                <tbody>
                    {rows.map((row, index) => (
                        <tr key={index}>
                            {row.map((cell, column) => (
                                <td key={column}>{cell}</td>
                            ))}
                        </tr>
                    ))}

                    {!rows.length && (
                        <tr>
                            <td colSpan={headers.length}>
                                No records found.
                            </td>
                        </tr>
                    )}
                </tbody>
            </table>
        </div>
    );
}

function DistributionChart({ values = {} }) {
    const data = Object.entries(values).map(
        ([name, value]) => ({ name, value })
    );

    if (!data.length) {
        return <div className="sec-notice">No data.</div>;
    }

    return (
        <ResponsiveContainer width="100%" height={290}>
            <PieChart>
                <Pie
                    data={data}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={65}
                    outerRadius={100}
                    paddingAngle={3}
                >
                    {data.map((entry, index) => (
                        <Cell
                            key={entry.name}
                            fill={
                                COLORS[entry.name] ||
                                CHART_COLORS[index % CHART_COLORS.length]
                            }
                        />
                    ))}
                </Pie>

                <Tooltip />
                <Legend />
            </PieChart>
        </ResponsiveContainer>
    );
}


// ==========================================
// SECURITY OVERVIEW
// ==========================================

function Overview({ facilityId, days }) {
    const { data, loading, error } = useLoad(
        () => security.getFacilityAnalysis(facilityId, days),
        [facilityId, days]
    );

    if (!data) {
        return <LoadingState loading={loading} error={error} />;
    }

    const ml = data.ml_summary || {};
    const metrics = ml.model_metrics || {};

    return (
        <>
            <div className="sec-kpi-grid">
                <KPI
                    label="Access Events"
                    value={formatNumber(data.total_access_events)}
                />

                <KPI
                    label="Unauthorized Access"
                    value={formatNumber(data.unauthorized_access_events)}
                    color="#ef4444"
                />

                <KPI
                    label="Suspicious CCTV Events"
                    value={formatNumber(data.suspicious_cctv_events)}
                    color="#f97316"
                />

                <KPI
                    label="Active Visitors"
                    value={data.active_visitors}
                />

                <KPI
                    label="Detected Alert Candidates"
                    value={data.total_alerts}
                    color="#eab308"
                    subtitle={`Last ${days} days`}
                />

                <KPI
                    label="ML Anomalies"
                    value={ml.total_anomalies ?? 0}
                    color="#818cf8"
                />
            </div>

            <div className="sec-two-column">
                <Panel title="Detected Alert Severity">
                    <DistributionChart
                        values={data.severity_summary}
                    />
                </Panel>

                <Panel title="Access Control Infrastructure">
                    <div className="sec-detail-grid">
                        <KPI
                            label="Access Points"
                            value={data.total_access_points}
                        />

                        <KPI
                            label="Restricted Points"
                            value={data.restricted_access_points}
                        />

                        <KPI
                            label="Denied Events"
                            value={data.denied_access_events}
                        />

                        <KPI
                            label="Visitor Records"
                            value={data.total_visitors}
                        />
                    </div>
                </Panel>
            </div>

            <Panel title="Isolation Forest — Model Evaluation">
                <div className="sec-notice">
                    Model status: {ml.status || 'Unavailable'}.
                    Evaluation metrics are based on synthetic
                    held-out access events.
                </div>

                <div className="sec-kpi-grid">
                    {['accuracy', 'precision', 'recall', 'f1'].map(
                        (key) => (
                            <KPI
                                key={key}
                                label={key.toUpperCase()}
                                value={
                                    metrics[key] != null
                                        ? `${Number(metrics[key]).toFixed(2)}%`
                                        : '—'
                                }
                            />
                        )
                    )}
                </div>
            </Panel>

            <Panel title="Priority Detected Events">
                <Table
                    headers={[
                        'Severity',
                        'Alert',
                        'Location',
                        'Detection',
                        'Detected At',
                    ]}
                    rows={(data.alerts || []).slice(0, 15).map(
                        (alert) => [
                            <Badge value={alert.severity} />,
                            alert.title,
                            alert.location || '—',
                            alert.detection_method,
                            formatDate(alert.detected_at),
                        ]
                    )}
                />
            </Panel>
        </>
    );
}


// ==========================================
// ACCESS CONTROL
// ==========================================

function AccessControl({ facilityId, days }) {
    const { data, loading, error } = useLoad(
        () => security.getAccessAnalytics(facilityId, days),
        [facilityId, days]
    );

    if (!data) {
        return <LoadingState loading={loading} error={error} />;
    }

    return (
        <>
            <div className="sec-kpi-grid">
                <KPI label="Total Events" value={formatNumber(data.total_events)} />
                <KPI label="Granted" value={formatNumber(data.granted_events)} color="#22c55e" />
                <KPI label="Denied" value={data.denied_events} color="#f97316" />
                <KPI label="Unauthorized" value={data.unauthorized_events} color="#ef4444" />
                <KPI label="Denial Rate" value={`${data.denial_rate}%`} />
            </div>

            <Panel title="Daily Access Trends">
                <ResponsiveContainer width="100%" height={320}>
                    <LineChart data={data.daily_trends}>
                        <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
                        <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                        <YAxis />
                        <Tooltip />
                        <Legend />

                        <Line
                            type="monotone"
                            dataKey="granted"
                            stroke="#22c55e"
                            dot={false}
                        />

                        <Line
                            type="monotone"
                            dataKey="denied"
                            stroke="#f97316"
                            dot={false}
                        />

                        <Line
                            type="monotone"
                            dataKey="unauthorized"
                            stroke="#ef4444"
                            dot={false}
                        />
                    </LineChart>
                </ResponsiveContainer>
            </Panel>

            <Panel title="Hourly Access Activity — IST">
                <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={data.hourly_distribution}>
                        <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
                        <XAxis dataKey="hour" />
                        <YAxis />
                        <Tooltip />
                        <Legend />

                        <Bar dataKey="total_events" fill="#6366f1" />
                        <Bar dataKey="unauthorized" fill="#ef4444" />
                    </BarChart>
                </ResponsiveContainer>
            </Panel>

            <div className="sec-two-column">
                <Panel title="Access Methods">
                    <DistributionChart values={data.access_method_distribution} />
                </Panel>

                <Panel title="Denial Reasons">
                    <DistributionChart values={data.denial_reasons} />
                </Panel>
            </div>

            <Panel title="Access Point Risk Analysis">
                <Table
                    headers={[
                        'Code',
                        'Access Point',
                        'Restricted',
                        'Events',
                        'Denied',
                        'Unauthorized',
                        'Denial Rate',
                    ]}
                    rows={data.access_points.map((point) => [
                        point.access_point_code,
                        point.access_point_name,
                        point.is_restricted ? 'Yes' : 'No',
                        point.total_events,
                        point.denied,
                        point.unauthorized,
                        `${point.denial_rate}%`,
                    ])}
                />
            </Panel>
        </>
    );
}


// ==========================================
// CCTV MONITORING
// ==========================================

function CCTVMonitoring({ facilityId, days }) {
    const { data, loading, error } = useLoad(
        () => security.getCCTVAnalytics(facilityId, days),
        [facilityId, days]
    );

    if (!data) {
        return <LoadingState loading={loading} error={error} />;
    }

    return (
        <>
            <div className="sec-notice">
                CCTV monitoring uses synthetic event metadata.
                Live video feeds are not connected.
            </div>

            <div className="sec-kpi-grid">
                <KPI label="Total Events" value={formatNumber(data.total_events)} />
                <KPI label="Normal Events" value={formatNumber(data.normal_events)} color="#22c55e" />
                <KPI label="Suspicious Events" value={data.suspicious_events} color="#ef4444" />
                <KPI label="Suspicious Rate" value={`${data.suspicious_event_rate}%`} />
            </div>

            <div className="sec-two-column">
                <Panel title="CCTV Event Distribution">
                    <DistributionChart values={data.event_type_distribution} />
                </Panel>

                <Panel title="Event Severity">
                    <DistributionChart values={data.severity_distribution} />
                </Panel>
            </div>

            <Panel title="Camera Analytics">
                <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={data.camera_analytics}>
                        <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
                        <XAxis dataKey="camera_code" />
                        <YAxis />
                        <Tooltip />
                        <Legend />

                        <Bar dataKey="suspicious_events" fill="#f97316" />
                        <Bar dataKey="critical_events" fill="#ef4444" />
                    </BarChart>
                </ResponsiveContainer>
            </Panel>

            <Panel title="Recent Suspicious CCTV Events">
                <Table
                    headers={[
                        'Camera',
                        'Location',
                        'Event',
                        'Severity',
                        'Confidence',
                        'Detected At',
                    ]}
                    rows={data.recent_suspicious_events.map((event) => [
                        event.camera_code,
                        event.location,
                        event.event_type.replaceAll('_', ' '),
                        <Badge value={event.severity} />,
                        `${(event.confidence * 100).toFixed(1)}%`,
                        formatDate(event.recorded_at),
                    ])}
                />
            </Panel>
        </>
    );
}


// ==========================================
// VISITOR MANAGEMENT
// ==========================================

function VisitorManagement({ facilityId, days }) {
    const [filter, setFilter] = useState('ALL');
    const [movement, setMovement] = useState(null);
    const [movementLoading, setMovementLoading] = useState(false);
    const [movementError, setMovementError] = useState('');

    const { data, loading, error } = useLoad(
        () => security.getVisitorAnalytics(facilityId, days),
        [facilityId, days]
    );

    async function loadMovement(visitorCode) {
        setMovementLoading(true);
        setMovementError('');
        setMovement(null);

        try {
            const result = await security.getVisitorMovement(
                facilityId,
                visitorCode
            );

            setMovement(result);
        } catch (err) {
            setMovementError(err.message);
        } finally {
            setMovementLoading(false);
        }
    }

    if (!data) {
        return <LoadingState loading={loading} error={error} />;
    }

    const visitors = data.visitors.filter((visitor) => {
        if (filter === 'ACTIVE') return !visitor.check_out_at;

        if (filter === 'OVERSTAYED') return visitor.is_overstayed;

        if (filter === 'CHECKED_OUT') return !!visitor.check_out_at;

        return true;
    });

    return (
        <>
            <div className="sec-kpi-grid">
                <KPI label="Total Visitors" value={data.total_visitors} />
                <KPI label="Active Visitors" value={data.active_visitors} color="#22c55e" />
                <KPI label="Checked Out" value={data.checked_out_visitors} />
                <KPI label="Recorded Overstays" value={data.overstayed_visitors} color="#f97316" />
                <KPI label="Active Overstays" value={data.active_overstays} color="#ef4444" />
                <KPI label="Average Visit" value={`${data.average_visit_duration_minutes} min`} />
            </div>

            <Panel title="Visitor Type Distribution">
                <DistributionChart values={data.visitor_type_distribution} />
            </Panel>

            <Panel title="Visitor Records">
                <div className="sec-toolbar">
                    <select
                        value={filter}
                        onChange={(event) => setFilter(event.target.value)}
                    >
                        <option value="ALL">All Visitors</option>
                        <option value="ACTIVE">Active Visitors</option>
                        <option value="OVERSTAYED">Overstayed</option>
                        <option value="CHECKED_OUT">Checked Out</option>
                    </select>

                    <span>{visitors.length} records</span>
                </div>

                <Table
                    headers={[
                        'Visitor',
                        'Type',
                        'Authorized Space',
                        'Check-in',
                        'Expected Checkout',
                        'Status',
                        'Overstay',
                        'Movement',
                    ]}
                    rows={visitors.map((visitor) => [
                        visitor.visitor_code,
                        visitor.visitor_type,
                        visitor.authorized_space || '—',
                        formatDate(visitor.check_in_at),
                        formatDate(visitor.expected_checkout_at),
                        <Badge value={visitor.visit_status} />,
                        `${Number(visitor.overstay_minutes || 0).toFixed(0)} min`,
                        <button
                            className="sec-button"
                            disabled={movementLoading}
                            onClick={() => loadMovement(visitor.visitor_code)}
                        >
                            View Timeline
                        </button>,
                    ])}
                />
            </Panel>

            <LoadingState
                loading={movementLoading}
                error={movementError}
            />

            {movement && (
                <Panel title={`Movement Timeline — ${movement.visitor_code}`}>
                    <div className="sec-notice">
                        Last recorded access location:{' '}
                        {movement.last_recorded_location || 'Unknown'}.
                        This is not continuous location tracking.
                    </div>

                    <Table
                        headers={[
                            'Timestamp',
                            'Access Point',
                            'Location',
                            'Direction',
                            'Result',
                            'Method',
                        ]}
                        rows={movement.timeline.map((event) => [
                            formatDate(event.recorded_at),
                            event.access_point_code,
                            event.location,
                            event.direction,
                            <Badge value={event.access_result} />,
                            event.access_method,
                        ])}
                    />
                </Panel>
            )}
        </>
    );
}


// ==========================================
// SECURITY ALERTS
// ==========================================

function SecurityAlerts({ facilityId, onInvestigate }) {
    const [status, setStatus] = useState('');
    const [severity, setSeverity] = useState('');
    const [refresh, setRefresh] = useState(0);
    const [busy, setBusy] = useState(false);
    const [message, setMessage] = useState('');
    const [actionError, setActionError] = useState('');

    const { data, loading, error } = useLoad(
        () => security.getAlerts(facilityId, { status, severity }),
        [facilityId, status, severity, refresh]
    );

    async function generate() {
        setBusy(true);
        setMessage('');
        setActionError('');

        try {
            const result = await security.generateAlerts(facilityId, 90);

            setMessage(
                `${result.created_alerts} new alerts created. ` +
                `${result.duplicate_alerts_skipped} duplicates skipped.`
            );

            setRefresh((value) => value + 1);
        } catch (err) {
            setActionError(err.message);
        } finally {
            setBusy(false);
        }
    }

    return (
        <>
            <div className="sec-toolbar">
                <select
                    value={status}
                    onChange={(event) => setStatus(event.target.value)}
                >
                    <option value="">All Statuses</option>
                    <option value="OPEN">Open</option>
                    <option value="INVESTIGATING">Investigating</option>
                    <option value="RESOLVED">Resolved</option>
                    <option value="FALSE_POSITIVE">False Positive</option>
                </select>

                <select
                    value={severity}
                    onChange={(event) => setSeverity(event.target.value)}
                >
                    <option value="">All Severities</option>
                    <option value="CRITICAL">Critical</option>
                    <option value="HIGH">High</option>
                    <option value="MEDIUM">Medium</option>
                    <option value="LOW">Low</option>
                </select>

                <button
                    className="sec-button sec-primary"
                    disabled={busy}
                    onClick={generate}
                >
                    {busy ? 'Generating...' : 'Generate Alerts'}
                </button>
            </div>

            {message && <div className="sec-notice">{message}</div>}
            {actionError && <div className="sec-error">{actionError}</div>}

            <LoadingState loading={loading} error={error} />

            {data && (
                <>
                    <div className="sec-notice">
                        Stored alerts across all historical reporting
                        periods. These counts differ from the selected
                        analytics window.
                    </div>

                    <div className="sec-kpi-grid">
                        <KPI label="Total Stored Alerts" value={data.total_alerts} />
                        <KPI label="Open" value={data.open_alerts} color="#ef4444" />
                        <KPI label="Investigating" value={data.investigating_alerts} color="#eab308" />
                        <KPI label="Resolved" value={data.resolved_alerts} color="#22c55e" />
                        <KPI label="False Positives" value={data.false_positive_alerts} />
                    </div>

                    <Panel title={`Security Alerts (${data.filtered_alerts})`}>
                        <Table
                            headers={[
                                'ID',
                                'Severity',
                                'Alert',
                                'Location',
                                'Detection',
                                'Status',
                                'Timestamp',
                                'Action',
                            ]}
                            rows={data.alerts.map((alert) => [
                                `#${alert.alert_id}`,
                                <Badge value={alert.severity} />,
                                alert.title,
                                alert.location || '—',
                                alert.detection_method,
                                <Badge value={alert.status} />,
                                formatDate(alert.detected_at),
                                <button
                                    className="sec-button"
                                    onClick={() => onInvestigate(alert.alert_id)}
                                >
                                    View Details
                                </button>,
                            ])}
                        />
                    </Panel>
                </>
            )}
        </>
    );
}


// ==========================================
// INCIDENT INVESTIGATION
// ==========================================

function IncidentInvestigation({ alertId }) {
    const [alert, setAlert] = useState(null);
    const [notes, setNotes] = useState('');
    const [status, setStatus] = useState('');
    const [loading, setLoading] = useState(false);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');

    useEffect(() => {
        if (!alertId) return;

        let active = true;

        setLoading(true);
        setError('');
        setAlert(null);

        security.getAlertDetails(alertId)
            .then((result) => {
                if (active) setAlert(result);
            })
            .catch((err) => {
                if (active) setError(err.message);
            })
            .finally(() => {
                if (active) setLoading(false);
            });

        return () => {
            active = false;
        };
    }, [alertId]);

    async function update() {
        if (!status || !notes.trim()) {
            setError('Select a status and enter investigation notes.');
            return;
        }

        setBusy(true);
        setError('');
        setMessage('');

        try {
            const result = await security.updateAlertStatus(
                alertId,
                status,
                notes
            );

            setAlert(result);
            setNotes('');
            setStatus('');
            setMessage('Investigation updated successfully.');
        } catch (err) {
            setError(err.message);
        } finally {
            setBusy(false);
        }
    }

    if (!alertId) {
        return (
            <div className="sec-notice">
                Open the Security Alerts tab and select View Details
                to investigate an alert.
            </div>
        );
    }

    if (!alert) {
        return <LoadingState loading={loading} error={error} />;
    }

    const terminal = ['RESOLVED', 'FALSE_POSITIVE'].includes(
        alert.status
    );

    return (
        <>
            <Panel title={`Investigation — Alert #${alert.alert_id}`}>
                <div className="sec-toolbar">
                    <Badge value={alert.severity} />
                    <Badge value={alert.status} />
                </div>

                <h2>{alert.title}</h2>
                <p>{alert.description}</p>

                <div className="sec-detail-grid">
                    <KPI label="Location" value={alert.location || '—'} />
                    <KPI label="Person Code" value={alert.person_code || '—'} />
                    <KPI label="Detection Method" value={alert.detection_method} />
                    <KPI
                        label="Anomaly Score"
                        value={alert.anomaly_score?.toFixed(4) ?? '—'}
                    />
                    <KPI label="Detected At" value={formatDate(alert.detected_at)} />
                    <KPI label="Resolved At" value={formatDate(alert.resolved_at)} />
                </div>
            </Panel>

            <Panel title="Detection Evidence">
                <pre className="sec-evidence">
                    {JSON.stringify(alert.evidence, null, 2)}
                </pre>
            </Panel>

            <Panel title="Recommended Action">
                <p>{alert.recommended_action || 'No recommendation available.'}</p>
            </Panel>

            <Panel title="Investigation History">
                <pre className="sec-evidence">
                    {alert.investigation_notes || 'No investigation notes yet.'}
                </pre>
            </Panel>

            <Panel title="Update Investigation">
                {terminal ? (
                    <div className="sec-notice">
                        This investigation is closed. Reopening is not supported.
                    </div>
                ) : (
                    <>
                        <select
                            value={status}
                            onChange={(event) => setStatus(event.target.value)}
                        >
                            <option value="">Select New Status</option>

                            {alert.status === 'OPEN' && (
                                <option value="INVESTIGATING">Investigating</option>
                            )}

                            <option value="RESOLVED">Resolved</option>
                            <option value="FALSE_POSITIVE">False Positive</option>
                        </select>

                        <textarea
                            rows={5}
                            maxLength={5000}
                            placeholder="Enter investigation findings..."
                            value={notes}
                            onChange={(event) => setNotes(event.target.value)}
                        />

                        <button
                            className="sec-button sec-primary"
                            disabled={busy || !status || !notes.trim()}
                            onClick={update}
                        >
                            {busy ? 'Updating...' : 'Update Investigation'}
                        </button>
                    </>
                )}

                {error && <div className="sec-error">{error}</div>}
                {message && <div className="sec-notice">{message}</div>}
            </Panel>
        </>
    );
}


// ==========================================
// AI SECURITY AGENT
// ==========================================

function AISecurityAgent({ facilityId, days }) {
    const [question, setQuestion] = useState('');
    const [messages, setMessages] = useState([]);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');

    const suggestions = [
        'Which security incidents require immediate attention?',
        'Which access points have the highest unauthorized activity?',
        'Summarize suspicious CCTV events.',
        'Are any visitors currently overstaying?',
        'Explain the Isolation Forest anomaly detection results.',
    ];

    async function ask(text) {
        const query = text.trim();

        if (!query || busy) return;

        setBusy(true);
        setError('');
        setQuestion('');

        setMessages((previous) => [
            ...previous,
            { role: 'user', text: query },
        ]);

        try {
            const result = await security.askAgent(
                facilityId,
                query,
                days
            );

            setMessages((previous) => [
                ...previous,
                {
                    role: 'assistant',
                    text: result.answer,
                    mode: result.mode,
                },
            ]);
        } catch (err) {
            setError(err.message);
        } finally {
            setBusy(false);
        }
    }

    return (
        <Panel title="AI Security Agent">
            <div className="sec-notice">
                Gemini-powered analysis of synthetic security data.
                Responses are advisory and require human verification.
                Analytics window: {days} days. Stored alerts may
                include older records.
            </div>

            <div className="sec-suggestions">
                {suggestions.map((suggestion) => (
                    <button
                        key={suggestion}
                        className="sec-button"
                        disabled={busy}
                        onClick={() => ask(suggestion)}
                    >
                        {suggestion}
                    </button>
                ))}
            </div>

            <div className="sec-chat">
                {!messages.length && (
                    <div className="sec-chat-empty">
                        Ask a question about facility security,
                        access events, visitors or suspicious activity.
                    </div>
                )}

                {messages.map((message, index) => (
                    <div
                        key={index}
                        className={`sec-message sec-message-${message.role}`}
                    >
                        <strong>
                            {message.role === 'user' ? 'You' : 'Security AI'}
                        </strong>

                        <div className="sec-message-text">
                            {message.role === 'assistant' ? (
                                <ReactMarkdown>
                                    {message.text}
                                </ReactMarkdown>
                            ) : (
                                message.text
                            )}
                        </div>

                        {message.mode && (
                            <small>Powered by {message.mode}</small>
                        )}
                    </div>
                ))}

                {busy && (
                    <div className="sec-notice">
                        Analyzing security intelligence...
                    </div>
                )}
            </div>

            {error && <div className="sec-error">{error}</div>}

            <form
                className="sec-chat-form"
                onSubmit={(event) => {
                    event.preventDefault();
                    ask(question);
                }}
            >
                <input
                    value={question}
                    maxLength={1000}
                    placeholder="Ask the Security AI Agent..."
                    onChange={(event) => setQuestion(event.target.value)}
                />

                <button
                    className="sec-button sec-primary"
                    disabled={busy || !question.trim()}
                    type="submit"
                >
                    {busy ? 'Analyzing...' : 'Ask Agent'}
                </button>
            </form>
        </Panel>
    );
}


// ==========================================
// MAIN SECURITY DASHBOARD
// ==========================================

export default function SecurityDashboard({
    facilityId = 1,
}) {
    const [tab, setTab] = useState('Overview');
    const [days, setDays] = useState(30);
    const [selectedAlert, setSelectedAlert] = useState(null);

    useEffect(() => {
        setSelectedAlert(null);
        setTab('Overview');
    }, [facilityId]);

    function investigate(alertId) {
        setSelectedAlert(alertId);
        setTab('Incident Investigation');
    }

    return (
        <div className="security-dashboard">
            <header className="sec-header">
                <div>
                    <span className="sec-eyebrow">
                        FACILITY SECURITY INTELLIGENCE
                    </span>

                    <h1>Security Operations Center</h1>

                    <p>
                        Access control, CCTV intelligence, visitor
                        monitoring and incident investigation.
                    </p>
                </div>

                <select
                    value={days}
                    onChange={(event) => setDays(Number(event.target.value))}
                >
                    <option value={7}>Last 7 Days</option>
                    <option value={30}>Last 30 Days</option>
                    <option value={60}>Last 60 Days</option>
                    <option value={90}>Last 90 Days</option>
                </select>
            </header>

            <div className="sec-notice">
                Demonstration environment — synthetic security data,
                not live surveillance or confirmed incidents.
            </div>

            <nav className="sec-tabs">
                {TABS.map((item) => (
                    <button
                        key={item}
                        className={tab === item ? 'active' : ''}
                        onClick={() => setTab(item)}
                    >
                        {item}
                    </button>
                ))}
            </nav>

            <main
                className="sec-content"
                key={`${facilityId}-${tab}`}
            >
                {tab === 'Overview' && (
                    <Overview facilityId={facilityId} days={days} />
                )}

                {tab === 'Access Control' && (
                    <AccessControl facilityId={facilityId} days={days} />
                )}

                {tab === 'CCTV Monitoring' && (
                    <CCTVMonitoring facilityId={facilityId} days={days} />
                )}

                {tab === 'Visitor Management' && (
                    <VisitorManagement facilityId={facilityId} days={days} />
                )}

                {tab === 'Security Alerts' && (
                    <SecurityAlerts
                        facilityId={facilityId}
                        onInvestigate={investigate}
                    />
                )}

                {tab === 'Incident Investigation' && (
                    <IncidentInvestigation
                        key={selectedAlert}
                        alertId={selectedAlert}
                    />
                )}

                {tab === 'AI Security Agent' && (
                    <AISecurityAgent
                        facilityId={facilityId}
                        days={days}
                    />
                )}
            </main>
        </div>
    );
}