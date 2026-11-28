import { useEffect, useState } from 'react';
import {
    BarChart,
    Bar,
    LineChart,
    Line,
    CartesianGrid,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    Legend,
} from 'recharts';

import * as api from '../services/occupancyService';
import './OccupancyDashboard.css';

const TABS = [
    'Overview',
    'Space Utilization',
    'Heatmap',
    'Occupancy Forecast',
    'Alerts',
    'Recommendations',
    'AI Occupancy Agent',
];

const QUESTIONS = [
    'Which spaces are underutilized?',
    'Which rooms experience frequent overcrowding?',
    'How can we optimize workspace allocation?',
    'What is the occupancy forecast for the next 24 hours?',
    'Which alerts require attention?',
];

const num = (value, digits = 0) =>
    value == null
        ? '—'
        : Number(value).toLocaleString('en-IN', {
            maximumFractionDigits: digits,
        });

const pct = (value) =>
    value == null ? '—' : `${num(value, 2)}%`;

const when = (value) =>
    value
        ? new Date(value).toLocaleString('en-IN', {
            timeZone: 'Asia/Kolkata',
            day: '2-digit',
            month: 'short',
            hour: '2-digit',
            minute: '2-digit',
            hour12: false,
        })
        : '—';

const tip = {
    background: '#ffffff',
    border: '1px solid #e2e8f0',
    borderRadius: '8px',
    color: '#172033',
};

function useLoad(fn, deps) {
    const [state, setState] = useState({
        data: null,
        loading: true,
        error: '',
    });

    useEffect(() => {
        let active = true;

        setState({
            data: null,
            loading: true,
            error: '',
        });

        Promise.resolve()
            .then(fn)
            .then((data) => {
                if (active) {
                    setState({
                        data,
                        loading: false,
                        error: '',
                    });
                }
            })
            .catch((error) => {
                if (active) {
                    setState({
                        data: null,
                        loading: false,
                        error: error.message,
                    });
                }
            });

        return () => {
            active = false;
        };
    }, deps);

    return state;
}

function Status({ state }) {
    if (state.error) {
        return (
            <div className="status err">
                {state.error}
            </div>
        );
    }

    return (
        <div className="status">
            Loading occupancy data...
        </div>
    );
}

function Kpi({ label, value, sub, tone = '' }) {
    return (
        <div className={`kpi ${tone}`}>
            <span>{label}</span>
            <strong>{value}</strong>
            {sub && <small>{sub}</small>}
        </div>
    );
}

function Badge({ value }) {
    return (
        <span className={`occ-badge ${value}`}>
            {String(value || 'UNKNOWN').replaceAll('_', ' ')}
        </span>
    );
}

function PeriodSelector({ days, setDays }) {
    return (
        <div className="toolbar">
            <label>
                Historical period
                <select
                    value={days}
                    onChange={(e) => setDays(+e.target.value)}
                >
                    {[7, 14, 30, 60, 90].map((d) => (
                        <option key={d} value={d}>
                            Last {d} days
                        </option>
                    ))}
                </select>
            </label>
        </div>
    );
}

// ======================================================
// 1. OCCUPANCY OVERVIEW
// ======================================================

function Overview({ facilityId }) {
    const state = useLoad(
        () =>
            Promise.all([
                api.getFacilityAnalysis(facilityId),
                api.getUtilization(facilityId),
                api.getAlerts(facilityId),
            ]),
        [facilityId]
    );

    if (!state.data) {
        return <Status state={state} />;
    }

    const [analysis, utilization, alerts] = state.data;

    const stale = analysis.spaces.filter(
        (s) => s.status === 'STALE_TELEMETRY'
    ).length;

    return (
        <>
            <section className="kpis">
                <Kpi
                    label="Monitored spaces"
                    value={analysis.total_spaces}
                />

                <Kpi
                    label="Monitored capacity"
                    value={num(analysis.total_capacity)}
                    sub="People"
                />

                <Kpi
                    label="Latest recorded occupancy"
                    value={num(analysis.total_occupancy)}
                />

                <Kpi
                    label="Recorded utilization"
                    value={pct(analysis.utilization_percent)}
                />

                <Kpi
                    label="Business-hours utilization"
                    value={pct(utilization.business_hours_utilization)}
                    sub="Last 30 days of data"
                />

                <Kpi
                    label="Underutilized spaces"
                    value={utilization.underutilized_spaces}
                    tone="amber"
                />

                <Kpi
                    label="Unresolved historical alerts"
                    value={alerts.open_alerts}
                    tone="rose"
                />

                <Kpi
                    label="Stale telemetry"
                    value={stale}
                    sub="Spaces requiring connectivity checks"
                    tone={stale ? 'amber' : ''}
                />
            </section>

            {stale > 0 && (
                <div className="occ-notice">
                    Some occupancy readings are stale.
                    Recorded values should not be treated as live occupancy.
                </div>
            )}

            <div className="two">
                <section className="panel">
                    <h2>Recorded occupancy vs capacity</h2>

                    <ResponsiveContainer width="100%" height={300}>
                        <BarChart data={analysis.spaces}>
                            <CartesianGrid strokeDasharray="3 3" />
                            <XAxis dataKey="space_code" fontSize={11} />
                            <YAxis allowDecimals={false} />
                            <Tooltip contentStyle={tip} />
                            <Legend />

                            <Bar
                                dataKey="capacity"
                                name="Capacity"
                                fill="#94a3b8"
                                radius={[4, 4, 0, 0]}
                            />

                            <Bar
                                dataKey="current_occupancy"
                                name="Recorded occupancy"
                                fill="#0ea5e9"
                                radius={[4, 4, 0, 0]}
                            />
                        </BarChart>
                    </ResponsiveContainer>
                </section>

                <section className="panel">
                    <h2>Historical overcrowding by space</h2>

                    <ResponsiveContainer width="100%" height={300}>
                        <BarChart data={utilization.spaces}>
                            <CartesianGrid strokeDasharray="3 3" />
                            <XAxis dataKey="space_code" fontSize={11} />
                            <YAxis allowDecimals={false} />
                            <Tooltip contentStyle={tip} />

                            <Bar
                                dataKey="overcrowding_readings"
                                name="Overcrowding readings"
                                fill="#f43f5e"
                                radius={[4, 4, 0, 0]}
                            />
                        </BarChart>
                    </ResponsiveContainer>
                </section>
            </div>

            <section className="panel">
                <h2>Space monitoring</h2>

                <div className="scroll">
                    <table>
                        <thead>
                            <tr>
                                <th>Space</th>
                                <th>Floor</th>
                                <th>Capacity</th>
                                <th>Occupancy</th>
                                <th>Utilization</th>
                                <th>Available</th>
                                <th>Last reading (IST)</th>
                                <th>Status</th>
                            </tr>
                        </thead>

                        <tbody>
                            {analysis.spaces.map((space) => (
                                <tr key={space.space_id}>
                                    <td>
                                        <strong>{space.space_name}</strong>
                                        <div className="hint">
                                            {space.space_code}
                                        </div>
                                    </td>

                                    <td>{space.floor}</td>
                                    <td>{space.capacity}</td>
                                    <td>{space.current_occupancy}</td>
                                    <td>{pct(space.utilization_percent)}</td>
                                    <td>{space.available_capacity}</td>
                                    <td>{when(space.recorded_at)}</td>

                                    <td>
                                        <Badge value={space.status} />
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </section>
        </>
    );
}

// ======================================================
// 2. SPACE UTILIZATION
// ======================================================

function Utilization({ facilityId }) {
    const [days, setDays] = useState(30);

    const state = useLoad(
        () => api.getUtilization(facilityId, days),
        [facilityId, days]
    );

    return (
        <>
            <PeriodSelector days={days} setDays={setDays} />

            {!state.data ? (
                <Status state={state} />
            ) : (
                <>
                    <section className="kpis">
                        <Kpi
                            label="Business-hours utilization"
                            value={pct(
                                state.data.business_hours_utilization
                            )}
                        />

                        <Kpi
                            label="Occupancy readings"
                            value={num(state.data.total_readings)}
                        />

                        <Kpi
                            label="Underutilized spaces"
                            value={state.data.underutilized_spaces}
                            tone="amber"
                        />

                        <Kpi
                            label="Overcrowding readings"
                            value={state.data.total_overcrowding_readings}
                            tone="rose"
                        />
                    </section>

                    <section className="panel">
                        <h2>Business-hours utilization by space</h2>

                        <ResponsiveContainer width="100%" height={320}>
                            <BarChart data={state.data.spaces}>
                                <CartesianGrid strokeDasharray="3 3" />
                                <XAxis dataKey="space_code" fontSize={12} />
                                <YAxis unit="%" />
                                <Tooltip
                                    contentStyle={tip}
                                    formatter={(value) => pct(value)}
                                />

                                <Bar
                                    dataKey="business_hours_utilization"
                                    name="Utilization"
                                    fill="#14b8a6"
                                    radius={[5, 5, 0, 0]}
                                />
                            </BarChart>
                        </ResponsiveContainer>
                    </section>

                    <section className="panel">
                        <h2>Space utilization analysis</h2>

                        <div className="scroll">
                            <table>
                                <thead>
                                    <tr>
                                        <th>Space</th>
                                        <th>Type</th>
                                        <th>Capacity</th>
                                        <th>Average occupancy</th>
                                        <th>Peak occupancy</th>
                                        <th>Business-hours utilization</th>
                                        <th>Overcrowding readings</th>
                                        <th>Classification</th>
                                    </tr>
                                </thead>

                                <tbody>
                                    {state.data.spaces.map((s) => (
                                        <tr key={s.space_id}>
                                            <td>{s.space_name}</td>
                                            <td>{s.space_type.replaceAll('_', ' ')}</td>
                                            <td>{s.capacity}</td>
                                            <td>{num(s.average_occupancy, 2)}</td>
                                            <td>{s.peak_occupancy}</td>
                                            <td>{pct(s.business_hours_utilization)}</td>
                                            <td>{s.overcrowding_readings}</td>
                                            <td>
                                                <Badge value={s.classification} />
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </section>
                </>
            )}
        </>
    );
}

// ======================================================
// 3. OCCUPANCY HEATMAP
// ======================================================

function heatColor(value) {
    if (value == null) return '#e2e8f0';
    if (value > 100) return '#dc2626';
    if (value >= 85) return '#f97316';
    if (value >= 60) return '#0d9488';
    if (value >= 30) return '#5eead4';
    return '#ccfbf1';
}

function Heatmap({ facilityId }) {
    const [days, setDays] = useState(30);

    const state = useLoad(
        () => api.getHeatmap(facilityId, days),
        [facilityId, days]
    );

    return (
        <>
            <PeriodSelector days={days} setDays={setDays} />

            {!state.data ? (
                <Status state={state} />
            ) : (
                <section className="panel">
                    <h2>Hourly occupancy heatmap</h2>

                    <p className="hint">
                        Average weekday utilization by space and hour.
                        Time zone: Asia/Kolkata (IST).
                    </p>

                    <div className="occ-heatmap-scroll">
                        <div className="occ-heatmap">
                            <div className="occ-hm-row">
                                <strong>Space</strong>

                                {Array.from({ length: 24 }, (_, h) => (
                                    <span className="occ-hm-hour" key={h}>
                                        {String(h).padStart(2, '0')}
                                    </span>
                                ))}
                            </div>

                            {state.data.heatmap.map((space) => (
                                <div
                                    className="occ-hm-row"
                                    key={space.space_id}
                                >
                                    <span className="occ-hm-label">
                                        {space.space_name}
                                    </span>

                                    {Array.from({ length: 24 }, (_, h) => {
                                        const cell = space.hours.find(
                                            (item) => item.hour === h
                                        );

                                        const value = cell?.utilization;

                                        return (
                                            <span
                                                key={h}
                                                className="occ-hm-cell"
                                                style={{
                                                    background: heatColor(value),
                                                }}
                                                title={
                                                    `${space.space_name} | ` +
                                                    `${h}:00 IST | ${pct(value)}`
                                                }
                                                aria-label={
                                                    `${space.space_name}, ` +
                                                    `${h}:00, ${pct(value)}`
                                                }
                                            />
                                        );
                                    })}
                                </div>
                            ))}
                        </div>
                    </div>

                    <div className="occ-legend">
                        {[
                            ['#e2e8f0', 'No data'],
                            ['#ccfbf1', 'Below 30%'],
                            ['#5eead4', '30–59%'],
                            ['#0d9488', '60–84%'],
                            ['#f97316', '85–100%'],
                            ['#dc2626', 'Above 100%'],
                        ].map(([color, label]) => (
                            <span key={label}>
                                <i style={{ background: color }} />
                                {label}
                            </span>
                        ))}
                    </div>
                </section>
            )}
        </>
    );
}

// ======================================================
// 4. RANDOM FOREST OCCUPANCY FORECAST
// ======================================================

function Forecast({ facilityId }) {
    const [selected, setSelected] = useState('all');

    const state = useLoad(
        () => api.getForecast(facilityId),
        [facilityId]
    );

    if (!state.data) {
        return <Status state={state} />;
    }

    const data = state.data;
    const forecasts = data.forecasts || [];
    const metrics = data.model_metrics || {};

    const spaces = [
        ...new Map(
            forecasts.map((f) => [
                f.space_id,
                {
                    id: f.space_id,
                    name: f.space_name,
                },
            ])
        ).values(),
    ];

    const filtered =
        selected === 'all'
            ? forecasts
            : forecasts.filter(
                (f) => String(f.space_id) === selected
            );

    const grouped = {};

    filtered.forEach((f) => {
        const time = f.recorded_at;

        if (!grouped[time]) {
            grouped[time] = {
                recorded_at: time,
                predicted_occupancy: 0,
                capacity: 0,
            };
        }

        grouped[time].predicted_occupancy +=
            f.predicted_occupancy;

        grouped[time].capacity += f.capacity;
    });

    const chartData = Object.values(grouped).sort(
        (a, b) =>
            new Date(a.recorded_at) - new Date(b.recorded_at)
    );

    const risks = filtered.filter(
        (f) => f.overcrowding_risk
    );

    const staleForecast =
        chartData.length > 0 &&
        new Date(chartData[0].recorded_at).getTime() <
        Date.now();

    return (
        <>
            <div className="occ-notice">
                Forecasts are generated using Random Forest Regression
                for the 24 hours following the latest available readings.
                Predictions are estimates based on synthetic data.
            </div>

            {staleForecast && (
                <div className="occ-notice">
                    Part of the forecast window is already in the past.
                    Updated telemetry is needed for a fresh forecast.
                </div>
            )}

            <section className="kpis">
                <Kpi
                    label="Algorithm"
                    value="Random Forest"
                />

                <Kpi
                    label="Forecast horizon"
                    value={`${data.forecast_hours} hours`}
                />

                <Kpi
                    label="Hourly space forecasts"
                    value={num(data.total_forecasts)}
                />

                <Kpi
                    label="Model R²"
                    value={num(metrics.r2, 4)}
                    sub="Held-out historical evaluation"
                />

                <Kpi
                    label="Mean absolute error"
                    value={num(metrics.mae, 2)}
                    sub="People per space"
                />

                <Kpi
                    label="Root mean squared error"
                    value={num(metrics.rmse, 2)}
                    sub="People per space"
                />
            </section>

            <section className="panel">
                <div className="panel-head">
                    <h2>24-hour occupancy forecast</h2>

                    <select
                        value={selected}
                        onChange={(e) => setSelected(e.target.value)}
                    >
                        <option value="all">All spaces</option>

                        {spaces.map((s) => (
                            <option key={s.id} value={s.id}>
                                {s.name}
                            </option>
                        ))}
                    </select>
                </div>

                <ResponsiveContainer width="100%" height={340}>
                    <LineChart data={chartData}>
                        <CartesianGrid strokeDasharray="3 3" />

                        <XAxis
                            dataKey="recorded_at"
                            tickFormatter={when}
                            minTickGap={55}
                            fontSize={11}
                        />

                        <YAxis allowDecimals={false} />

                        <Tooltip
                            contentStyle={tip}
                            labelFormatter={when}
                        />

                        <Legend />

                        <Line
                            type="monotone"
                            dataKey="predicted_occupancy"
                            name="Predicted occupancy"
                            stroke="#0ea5e9"
                            strokeWidth={3}
                            dot={false}
                        />

                        <Line
                            dataKey="capacity"
                            name="Capacity"
                            stroke="#f43f5e"
                            strokeDasharray="5 5"
                            dot={false}
                        />
                    </LineChart>
                </ResponsiveContainer>
            </section>

            <section className="panel">
                <h2>Predicted overcrowding risks</h2>

                {risks.length === 0 ? (
                    <p className="hint">
                        No overcrowding predicted in the selected
                        forecast window.
                    </p>
                ) : (
                    <div className="scroll">
                        <table>
                            <thead>
                                <tr>
                                    <th>Space</th>
                                    <th>Time (IST)</th>
                                    <th>Predicted occupancy</th>
                                    <th>Capacity</th>
                                    <th>Predicted utilization</th>
                                </tr>
                            </thead>

                            <tbody>
                                {risks.map((f) => (
                                    <tr key={`${f.space_id}-${f.recorded_at}`}>
                                        <td>{f.space_name}</td>
                                        <td>{when(f.recorded_at)}</td>
                                        <td>{f.predicted_occupancy}</td>
                                        <td>{f.capacity}</td>
                                        <td>{pct(f.predicted_utilization)}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </section>
        </>
    );
}

// ======================================================
// 5. OCCUPANCY ALERT MANAGEMENT
// ======================================================

function Alerts({ facilityId }) {
    const [refresh, setRefresh] = useState(0);
    const [filter, setFilter] = useState('OPEN');
    const [busy, setBusy] = useState(false);
    const [message, setMessage] = useState('');
    const [error, setError] = useState('');

    const state = useLoad(
        () => api.getAlerts(facilityId),
        [facilityId, refresh]
    );

    async function generate() {
        setBusy(true);
        setError('');
        setMessage('');

        try {
            const result = await api.generateAlerts(facilityId);

            setMessage(
                `${result.new_alerts_created} new alerts generated.`
            );

            setRefresh((v) => v + 1);
        } catch (e) {
            setError(e.message);
        } finally {
            setBusy(false);
        }
    }

    async function resolve(alertId) {
        setBusy(true);
        setError('');
        setMessage('');

        try {
            await api.resolveAlert(alertId);

            setMessage(`Alert #${alertId} resolved.`);
            setRefresh((v) => v + 1);
        } catch (e) {
            setError(e.message);
        } finally {
            setBusy(false);
        }
    }

    if (!state.data) {
        return <Status state={state} />;
    }

    const data = state.data;

    const alerts = data.alerts.filter(
        (a) => filter === 'ALL' || a.status === filter
    );

    return (
        <>
            <section className="kpis">
                <Kpi
                    label="Total historical alerts"
                    value={data.total_alerts}
                />

                <Kpi
                    label="Unresolved alerts"
                    value={data.open_alerts}
                    tone="rose"
                />

                <Kpi
                    label="Resolved alerts"
                    value={data.resolved_alerts}
                />
            </section>

            <section className="panel">
                <div className="panel-head">
                    <h2>Occupancy alerts</h2>

                    <div className="controls">
                        <select
                            value={filter}
                            onChange={(e) => setFilter(e.target.value)}
                        >
                            <option value="ALL">All alerts</option>
                            <option value="OPEN">Unresolved</option>
                            <option value="RESOLVED">Resolved</option>
                        </select>

                        <button
                            disabled={busy}
                            onClick={generate}
                        >
                            Generate alerts
                        </button>
                    </div>
                </div>

                <p className="hint">
                    These alerts represent historical overcrowding
                    readings. An unresolved alert does not necessarily
                    indicate ongoing overcrowding.
                </p>

                {message && (
                    <div className="occ-success">{message}</div>
                )}

                {error && (
                    <div className="status err">{error}</div>
                )}

                <div className="scroll occ-alert-scroll">
                    <table>
                        <thead>
                            <tr>
                                <th>ID</th>
                                <th>Space</th>
                                <th>Occupancy / Capacity</th>
                                <th>Severity</th>
                                <th>Event time (IST)</th>
                                <th>Status</th>
                                <th>Action</th>
                            </tr>
                        </thead>

                        <tbody>
                            {alerts.map((a) => (
                                <tr key={a.alert_id}>
                                    <td>#{a.alert_id}</td>
                                    <td>{a.space_name}</td>
                                    <td>
                                        {a.occupancy_count} / {a.capacity}
                                    </td>

                                    <td>
                                        <Badge value={a.severity} />
                                    </td>

                                    <td>{when(a.created_at)}</td>

                                    <td>
                                        <Badge value={a.status} />
                                    </td>

                                    <td>
                                        {a.status === 'OPEN' ? (
                                            <button
                                                className="occ-action"
                                                disabled={busy}
                                                onClick={() => resolve(a.alert_id)}
                                            >
                                                Resolve
                                            </button>
                                        ) : (
                                            <span className="hint">
                                                {when(a.resolved_at)}
                                            </span>
                                        )}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>

                    {alerts.length === 0 && (
                        <p className="hint">
                            No matching alerts.
                        </p>
                    )}
                </div>
            </section>
        </>
    );
}

// ======================================================
// 6. SPACE OPTIMIZATION RECOMMENDATIONS
// ======================================================

function Recommendations({ facilityId }) {
    const [days, setDays] = useState(30);

    const state = useLoad(
        () => api.getRecommendations(facilityId, days),
        [facilityId, days]
    );

    return (
        <>
            <PeriodSelector days={days} setDays={setDays} />

            {!state.data ? (
                <Status state={state} />
            ) : (
                <>
                    <section className="kpis">
                        <Kpi
                            label="Total recommendations"
                            value={state.data.total_recommendations}
                        />

                        <Kpi
                            label="High priority"
                            value={
                                state.data.recommendations.filter(
                                    (r) => r.priority === 'HIGH'
                                ).length
                            }
                            tone="rose"
                        />

                        <Kpi
                            label="Medium priority"
                            value={
                                state.data.recommendations.filter(
                                    (r) => r.priority === 'MEDIUM'
                                ).length
                            }
                            tone="amber"
                        />
                    </section>

                    <section className="panel">
                        <h2>Workspace optimization recommendations</h2>

                        {state.data.recommendations.map((r, index) => (
                            <div className="rec" key={index}>
                                <div>
                                    <strong>{r.space_name}</strong>
                                    <Badge value={r.priority} />
                                </div>

                                <small>
                                    {r.type?.replaceAll('_', ' ')}
                                </small>

                                <p>{r.recommendation}</p>

                                {r.utilization_percent != null && (
                                    <small>
                                        Utilization: {pct(r.utilization_percent)}
                                    </small>
                                )}

                                {r.overcrowding_readings != null && (
                                    <small>
                                        Historical overcrowding readings:
                                        {' '}{r.overcrowding_readings}
                                    </small>
                                )}
                            </div>
                        ))}

                        {state.data.recommendations.length === 0 && (
                            <p className="hint">
                                No optimization recommendations available.
                            </p>
                        )}
                    </section>
                </>
            )}
        </>
    );
}

// ======================================================
// 7. GEMINI OCCUPANCY AI AGENT
// ======================================================

function RichText({ text }) {
    return String(text).split('\n').map((line, i) => {
        const heading = /^#{1,6}\s+/.test(line);
        const bullet = /^\s*[*-]\s+/.test(line);

        const clean = line
            .replace(/^#{1,6}\s+/, '')
            .replace(/^\s*[*-]\s+/, '');

        const parts = clean
            .split(/(\*\*[^*]+\*\*)/g)
            .map((part, j) =>
                part.startsWith('**') && part.endsWith('**')
                    ? <strong key={j}>{part.slice(2, -2)}</strong>
                    : part
            );

        return (
            <div
                key={i}
                className={
                    heading
                        ? 'occ-chat-heading'
                        : bullet
                            ? 'li'
                            : ''
                }
            >
                {bullet ? '• ' : ''}
                {parts}
            </div>
        );
    });
}

function OccupancyAI({ facilityId }) {
    const [messages, setMessages] = useState([]);
    const [question, setQuestion] = useState('');
    const [busy, setBusy] = useState(false);

    async function send(value) {
        const q = (value ?? question).trim();

        if (!q || busy) return;

        setQuestion('');
        setBusy(true);

        setMessages((previous) => [
            ...previous,
            { role: 'user', text: q },
        ]);

        try {
            const result = await api.askAgent(facilityId, q);

            setMessages((previous) => [
                ...previous,
                {
                    role: 'agent',
                    text: result.answer,
                    mode: result.mode,
                },
            ]);
        } catch (e) {
            setMessages((previous) => [
                ...previous,
                {
                    role: 'agent',
                    text: `Unable to answer: ${e.message}`,
                },
            ]);
        } finally {
            setBusy(false);
        }
    }

    return (
        <section className="panel chat">
            <h2>AI Occupancy Agent</h2>

            <p className="hint">
                Ask questions about space utilization, overcrowding,
                occupancy forecasts and workspace optimization.
                Answers are grounded in facility demonstration data.
            </p>

            <div className="chips">
                {QUESTIONS.map((q) => (
                    <button
                        key={q}
                        className="chip"
                        disabled={busy}
                        onClick={() => send(q)}
                    >
                        {q}
                    </button>
                ))}
            </div>

            <div className="msgs">
                {messages.length === 0 && (
                    <p className="hint">
                        Ask a question or select a suggested question.
                    </p>
                )}

                {messages.map((m, i) => (
                    <div key={i} className={`msg ${m.role}`}>
                        <div className="bubble">
                            {m.role === 'agent'
                                ? <RichText text={m.text} />
                                : m.text}
                        </div>

                        {m.mode && (
                            <small className="hint">
                                Powered by{' '}
                                {m.mode === 'gemini'
                                    ? 'Gemini'
                                    : 'Rule-based fallback'}
                            </small>
                        )}
                    </div>
                ))}

                {busy && (
                    <div className="msg agent">
                        <div className="bubble">
                            Analyzing occupancy data...
                        </div>
                    </div>
                )}
            </div>

            <form
                className="ask-row"
                onSubmit={(e) => {
                    e.preventDefault();
                    send();
                }}
            >
                <input
                    value={question}
                    maxLength={1000}
                    placeholder="Ask about occupancy or space utilization..."
                    onChange={(e) => setQuestion(e.target.value)}
                />

                <button
                    type="submit"
                    disabled={busy || !question.trim()}
                >
                    {busy ? 'Analyzing...' : 'Ask'}
                </button>
            </form>
        </section>
    );
}

// ======================================================
// MAIN OCCUPANCY DASHBOARD
// ======================================================

export default function OccupancyDashboard({ facilityId }) {
    const [tab, setTab] = useState(TABS[0]);

    return (
        <div className="occupancy-dashboard">
            <div className="occ-header">
                <div>
                    <h2>Occupancy Intelligence</h2>
                    <p className="hint">
                        Space monitoring, utilization analytics,
                        ML forecasting and AI-powered optimization.
                    </p>
                </div>

                <span className="occ-module-label">
                    Occupancy Agent
                </span>
            </div>

            <nav className="occ-nav">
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

            <div key={facilityId}>
                {tab === 'Overview' && (
                    <Overview facilityId={facilityId} />
                )}

                {tab === 'Space Utilization' && (
                    <Utilization facilityId={facilityId} />
                )}

                {tab === 'Heatmap' && (
                    <Heatmap facilityId={facilityId} />
                )}

                {tab === 'Occupancy Forecast' && (
                    <Forecast facilityId={facilityId} />
                )}

                {tab === 'Alerts' && (
                    <Alerts facilityId={facilityId} />
                )}

                {tab === 'Recommendations' && (
                    <Recommendations facilityId={facilityId} />
                )}

                {tab === 'AI Occupancy Agent' && (
                    <OccupancyAI facilityId={facilityId} />
                )}
            </div>
        </div>
    );
}