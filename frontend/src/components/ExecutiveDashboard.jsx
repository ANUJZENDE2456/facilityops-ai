import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";

import {
    ResponsiveContainer,
    BarChart,
    Bar,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    Legend,
    PieChart,
    Pie,
    Cell,
} from "recharts";

import * as api from "../services/orchestrationService";
import "./ExecutiveDashboard.css";
import {
    downloadCampusReport,
    downloadFacilityReport,
} from "../services/orchestrationService";


const TABS = [
    "Campus Overview",
    "Facility Intelligence",
    "Agent Monitoring",
    "Financial Intelligence",
    "Recommendations",
    "Central AI Assistant",
    "Reports"
];

const COLORS = [
    "#38bdf8",
    "#22c55e",
    "#f59e0b",
    "#a78bfa",
    "#ef4444",
];

const money = (value) =>
    value == null
        ? "Unavailable"
        : new Intl.NumberFormat("en-IN", {
            style: "currency",
            currency: "INR",
            maximumFractionDigits: 2,
        }).format(value);

const number = (value) =>
    value == null
        ? "Unavailable"
        : Number(value).toLocaleString("en-IN", {
            maximumFractionDigits: 2,
        });

const readable = (value) =>
    String(value ?? "Unavailable").replaceAll("_", " ");


function Kpi({ label, value, note }) {
    return (
        <div className="exec-kpi">
            <span>{label}</span>
            <strong>{value}</strong>
            {note && <small>{note}</small>}
        </div>
    );
}


function Panel({ title, children }) {
    return (
        <section className="exec-panel">
            <h3>{title}</h3>
            {children}
        </section>
    );
}


function Badge({ value }) {
    return (
        <span
            className={`exec-badge exec-badge-${String(
                value
            ).toLowerCase()}`}
        >
            {readable(value)}
        </span>
    );
}


function Notice({ children }) {
    return (
        <div className="exec-notice">
            {children}
        </div>
    );
}


function Empty({ children }) {
    return (
        <div className="exec-empty">
            {children}
        </div>
    );
}


function CampusOverview({ data }) {

    const k = data.campus_kpis || {};

    const value = (key) => k[key]?.value;

    const coverage = (key) =>
        `${k[key]?.reporting_facilities ?? 0}/${data.total_facilities
        } facilities reporting`;

    const priorityData = Object.entries(
        data.priority_summary || {}
    )
        .filter(([, count]) => count > 0)
        .map(([name, count]) => ({
            name,
            value: count,
        }));

    const priorityColors = {
        CRITICAL: "#ef4444",
        HIGH: "#f97316",
        MEDIUM: "#eab308",
        LOW: "#22c55e",
    };

    return (
        <>
            <div className="exec-heading">
                <h2>Campus Executive Overview</h2>
                <p>
                    Consolidated intelligence across all facilities
                    and five operational agents.
                </p>
            </div>

            {data.facilities_with_data_quality_warnings > 0 && (
                <Notice>
                    {data.facilities_with_data_quality_warnings}
                    {" "}facilities have telemetry quality warnings.
                    Historical observations must not be treated
                    as live operational conditions.
                </Notice>
            )}

            <div className="exec-kpis">

                <Kpi
                    label="Total Facilities"
                    value={number(data.total_facilities)}
                />

                <Kpi
                    label="Agent Executions"
                    value={`${data.successful_agent_executions}/${data.total_agent_executions}`}
                    note="Successful analysis executions"
                />

                <Kpi
                    label="Facilities Requiring Attention"
                    value={number(
                        data.facilities_requiring_attention
                    )}
                />

                <Kpi
                    label="Operational Expenditure"
                    value={money(
                        value("total_operational_expenditure")
                    )}
                    note={coverage(
                        "total_operational_expenditure"
                    )}
                />

                <Kpi
                    label="Historical Energy Estimate"
                    value={`${number(
                        value("total_energy_consumption_kwh")
                    )} kWh`}
                    note="Meter aggregation not independently validated"
                />

                <Kpi
                    label="Monitored Assets"
                    value={number(value("total_assets"))}
                />

                <Kpi
                    label="Maintenance Alerts"
                    value={number(
                        value("total_maintenance_alerts")
                    )}
                    note="Includes telemetry warnings"
                />

                <Kpi
                    label="Monitored Spaces"
                    value={number(value("total_spaces"))}
                />

                <Kpi
                    label="Last Recorded Occupancy"
                    value={number(
                        value("last_recorded_occupancy")
                    )}
                    note="Not live occupancy"
                />

                <Kpi
                    label="Security Alerts"
                    value={number(
                        value("total_security_alerts")
                    )}
                />

                <Kpi
                    label="Monthly Vendor Savings Opportunity"
                    value={money(
                        value("vendor_savings_opportunity")
                    )}
                    note="Illustrative estimate"
                />

                <Kpi
                    label="Cross-Agent Recommendations"
                    value={number(
                        data.total_cross_agent_recommendations
                    )}
                />

            </div>

            <div className="exec-two">

                <Panel title="Facility Status">

                    {(data.facilities || []).map((facility) => (
                        <div
                            className="exec-facility-row"
                            key={facility.facility_id}
                        >
                            <div>
                                <strong>
                                    {facility.facility_name}
                                </strong>

                                <small>
                                    {
                                        facility.agent_summary
                                            .available_agents
                                    }/5 agents available
                                </small>
                            </div>

                            <Badge
                                value={facility.overall_status}
                            />
                        </div>
                    ))}

                </Panel>

                <Panel title="Recommendation Priorities">

                    {priorityData.length ? (
                        <ResponsiveContainer
                            width="100%"
                            height={280}
                        >
                            <PieChart>
                                <Pie
                                    data={priorityData}
                                    dataKey="value"
                                    nameKey="name"
                                    innerRadius={65}
                                    outerRadius={100}
                                    paddingAngle={3}
                                    label
                                >
                                    {priorityData.map((item) => (
                                        <Cell
                                            key={item.name}
                                            fill={
                                                priorityColors[
                                                item.name
                                                ]
                                            }
                                        />
                                    ))}
                                </Pie>

                                <Tooltip />
                                <Legend />
                            </PieChart>
                        </ResponsiveContainer>
                    ) : (
                        <Empty>No recommendations available.</Empty>
                    )}

                </Panel>

            </div>

            <Panel title="Facility Expenditure Comparison">

                <ResponsiveContainer width="100%" height={320}>
                    <BarChart
                        data={(data.facilities || []).map(
                            (facility) => ({
                                name: facility.facility_name,
                                expenditure:
                                    facility.kpis.total_expenditure,
                                forecast:
                                    facility.kpis
                                        .predicted_30_day_expenditure,
                            })
                        )}
                    >
                        <CartesianGrid
                            strokeDasharray="3 3"
                            stroke="#334155"
                        />

                        <XAxis
                            dataKey="name"
                            stroke="#94a3b8"
                            tick={{ fontSize: 11 }}
                        />

                        <YAxis
                            stroke="#94a3b8"
                            tickFormatter={(v) =>
                                `${(v / 100000).toFixed(1)}L`
                            }
                        />

                        <Tooltip formatter={(v) => money(v)} />

                        <Legend />

                        <Bar
                            dataKey="expenditure"
                            name="Recorded Expenditure"
                            fill={COLORS[0]}
                            radius={[5, 5, 0, 0]}
                        />

                        <Bar
                            dataKey="forecast"
                            name="30-Day Forecast"
                            fill={COLORS[1]}
                            radius={[5, 5, 0, 0]}
                        />

                    </BarChart>
                </ResponsiveContainer>

            </Panel>

        </>
    );
}


function FacilityIntelligence({ data, facilityId }) {

    const [selected, setSelected] = useState(
        facilityId ? String(facilityId) : ""
    );

    const facilities = data.facilities || [];

    const facility =
        facilities.find(
            (item) => String(item.facility_id) === selected
        ) || facilities[0];

    if (!facility) {
        return <Empty>No facilities available.</Empty>;
    }

    const k = facility.kpis || {};
    const quality = facility.data_quality || {};

    return (
        <>
            <div className="exec-heading">
                <h2>Facility Intelligence</h2>
                <p>
                    Unified operational and financial intelligence
                    for individual facilities.
                </p>
            </div>

            <div className="exec-toolbar">

                <select
                    value={String(facility.facility_id)}
                    onChange={(e) =>
                        setSelected(e.target.value)
                    }
                >
                    {facilities.map((item) => (
                        <option
                            key={item.facility_id}
                            value={item.facility_id}
                        >
                            {item.facility_name}
                        </option>
                    ))}
                </select>

                <Badge value={facility.overall_status} />

            </div>

            {quality.warning && (
                <Notice>
                    {quality.note}
                </Notice>
            )}

            <div className="exec-kpis">

                <Kpi
                    label="Historical Energy Estimate"
                    value={`${number(
                        k.energy_consumption_kwh
                    )} kWh`}
                />

                <Kpi
                    label="Estimated Energy Cost"
                    value={money(k.estimated_energy_cost)}
                    note="Do not add to expenditure again"
                />

                <Kpi
                    label="Peak Power Estimate"
                    value={`${number(k.peak_power_kw)} kW`}
                />

                <Kpi
                    label="Total Assets"
                    value={number(k.total_assets)}
                />

                <Kpi
                    label="Maintenance Alerts"
                    value={number(k.maintenance_alerts)}
                />

                <Kpi
                    label="Total Spaces"
                    value={number(k.total_spaces)}
                />

                <Kpi
                    label="Last Recorded Occupancy"
                    value={number(k.last_recorded_occupancy)}
                />

                <Kpi
                    label="Last Recorded Utilization"
                    value={
                        k.last_recorded_utilization_percent == null
                            ? "Unavailable"
                            : `${number(
                                k.last_recorded_utilization_percent
                            )}%`
                    }
                />

                <Kpi
                    label="Security Alerts"
                    value={number(k.security_alerts)}
                />

                <Kpi
                    label="Operational Expenditure"
                    value={money(k.total_expenditure)}
                />

                <Kpi
                    label="Budget Utilization"
                    value={
                        k.budget_utilization_percent == null
                            ? "Unavailable"
                            : `${number(
                                k.budget_utilization_percent
                            )}%`
                    }
                />

                <Kpi
                    label="Vendor Savings Opportunity"
                    value={money(k.vendor_savings_opportunity)}
                />

            </div>

            <Panel title="Telemetry Quality">

                <div className="exec-kpis">

                    <Kpi
                        label="Energy Telemetry"
                        value={readable(
                            quality.energy_telemetry?.status
                        )}
                    />

                    <Kpi
                        label="Energy Data Age"
                        value={`${number(
                            quality.energy_telemetry?.age_hours
                        )} hours`}
                    />

                    <Kpi
                        label="Assets With Stale Telemetry"
                        value={number(quality.stale_assets)}
                    />

                    <Kpi
                        label="Spaces With Stale Telemetry"
                        value={number(quality.stale_spaces)}
                    />

                </div>

            </Panel>

            <Panel title="Facility Recommendations">

                {(facility.cross_agent_recommendations || [])
                    .map((item) => (
                        <RecommendationCard
                            key={item.recommendation_key}
                            item={item}
                        />
                    ))}

                {!facility.cross_agent_recommendations?.length && (
                    <Empty>No recommendations available.</Empty>
                )}

            </Panel>

        </>
    );
}


function AgentMonitoring({ data }) {

    const rows = (data.facilities || []).flatMap(
        (facility) =>
            (facility.agent_summary?.agents || []).map(
                (agent) => ({
                    ...agent,
                    facility: facility.facility_name,
                    facilityId: facility.facility_id,
                })
            )
    );

    const totalSeconds = rows.reduce(
        (sum, row) =>
            sum + Number(row.execution_seconds || 0),
        0
    );

    return (
        <>
            <div className="exec-heading">
                <h2>Agent Monitoring</h2>
                <p>
                    Analysis execution status and performance
                    across all connected facilities.
                </p>
            </div>

            <div className="exec-kpis">

                <Kpi
                    label="Connected Agent Types"
                    value="5"
                />

                <Kpi
                    label="Successful Executions"
                    value={number(
                        data.successful_agent_executions
                    )}
                />

                <Kpi
                    label="Failed Executions"
                    value={number(
                        data.total_agent_executions -
                        data.successful_agent_executions
                    )}
                />

                <Kpi
                    label="Combined Execution Time"
                    value={`${number(totalSeconds)} s`}
                />

            </div>

            <Panel title="Agent Execution Details">

                <div className="exec-table-wrap">

                    <table className="exec-table">
                        <thead>
                            <tr>
                                <th>Facility</th>
                                <th>Agent</th>
                                <th>Status</th>
                                <th>Execution Time</th>
                                <th>Error</th>
                            </tr>
                        </thead>

                        <tbody>

                            {rows.map((row) => (
                                <tr
                                    key={`${row.facilityId}-${row.agent}`}
                                >
                                    <td>{row.facility}</td>

                                    <td>
                                        {row.agent.toUpperCase()}
                                    </td>

                                    <td>
                                        <Badge value={row.status} />
                                    </td>

                                    <td>
                                        {number(
                                            row.execution_seconds
                                        )} s
                                    </td>

                                    <td>{row.error || "—"}</td>
                                </tr>
                            ))}

                        </tbody>

                    </table>

                </div>

            </Panel>

            <Notice>
                Agent availability indicates successful analysis
                execution, not continuous sensor connectivity.
            </Notice>

        </>
    );
}


function FinancialIntelligence({ data }) {

    const k = data.campus_kpis || {};

    const actual =
        k.total_operational_expenditure?.value;

    const forecast =
        k.predicted_30_day_expenditure?.value;

    const savings =
        k.vendor_savings_opportunity?.value;

    const energy =
        k.total_estimated_energy_cost?.value;

    const comparable =
        data.period_days === 30 &&
        k.total_operational_expenditure?.complete &&
        k.predicted_30_day_expenditure?.complete;

    const change =
        comparable &&
            actual > 0 &&
            forecast != null
            ? ((forecast - actual) / actual) * 100
            : null;

    const chartData = (data.facilities || []).map(
        (facility) => ({
            name: facility.facility_name,
            expenditure: facility.kpis.total_expenditure,
            forecast:
                facility.kpis.predicted_30_day_expenditure,
            savings:
                facility.kpis.vendor_savings_opportunity,
        })
    );

    return (
        <>
            <div className="exec-heading">
                <h2>Financial Intelligence</h2>
                <p>
                    Campus expenditure, forecasting,
                    budget compliance and vendor opportunities.
                </p>
            </div>

            <div className="exec-kpis">

                <Kpi
                    label="Recorded Expenditure"
                    value={money(actual)}
                />

                <Kpi
                    label="30-Day Forecast"
                    value={money(forecast)}
                />

                <Kpi
                    label="Forecast Change"
                    value={
                        change == null
                            ? "Unavailable"
                            : `${number(change)}%`
                    }
                    note="Comparable 30-day periods only"
                />

                <Kpi
                    label="Historical Energy Cost Estimate"
                    value={money(energy)}
                    note="Separate analytical estimate"
                />

                <Kpi
                    label="Monthly Vendor Savings Opportunity"
                    value={money(savings)}
                />

                <Kpi
                    label="Annualized Vendor Opportunity"
                    value={money(
                        savings == null
                            ? null
                            : savings * 12
                    )}
                    note="Not realized savings"
                />

            </div>

            <Notice>
                {data.financial_note} Energy cost estimates
                must not be added again to recorded expenditure.
            </Notice>

            <Panel title="Recorded vs Forecast Expenditure">

                <ResponsiveContainer width="100%" height={320}>

                    <BarChart data={chartData}>

                        <CartesianGrid
                            strokeDasharray="3 3"
                            stroke="#334155"
                        />

                        <XAxis
                            dataKey="name"
                            stroke="#94a3b8"
                            tick={{ fontSize: 11 }}
                        />

                        <YAxis
                            stroke="#94a3b8"
                            tickFormatter={(v) =>
                                `${(v / 100000).toFixed(1)}L`
                            }
                        />

                        <Tooltip formatter={(v) => money(v)} />

                        <Legend />

                        <Bar
                            dataKey="expenditure"
                            name="Recorded Expenditure"
                            fill="#38bdf8"
                        />

                        <Bar
                            dataKey="forecast"
                            name="Forecast"
                            fill="#a78bfa"
                        />

                    </BarChart>

                </ResponsiveContainer>

            </Panel>

            <Panel title="Vendor Optimization Opportunities">

                <ResponsiveContainer width="100%" height={280}>

                    <BarChart data={chartData}>

                        <CartesianGrid
                            strokeDasharray="3 3"
                            stroke="#334155"
                        />

                        <XAxis
                            dataKey="name"
                            stroke="#94a3b8"
                            tick={{ fontSize: 11 }}
                        />

                        <YAxis stroke="#94a3b8" />

                        <Tooltip formatter={(v) => money(v)} />

                        <Bar
                            dataKey="savings"
                            name="Estimated Monthly Savings"
                            fill="#22c55e"
                            radius={[6, 6, 0, 0]}
                        />

                    </BarChart>

                </ResponsiveContainer>

            </Panel>

            <Panel title="Facility Financial Performance">

                <div className="exec-table-wrap">

                    <table className="exec-table">

                        <thead>
                            <tr>
                                <th>Facility</th>
                                <th>Expenditure</th>
                                <th>Budget Used</th>
                                <th>Forecast</th>
                                <th>Forecast Status</th>
                                <th>Vendor Opportunity</th>
                                <th>Illustrative ROI</th>
                            </tr>
                        </thead>

                        <tbody>

                            {(data.facilities || []).map(
                                (facility) => (
                                    <tr key={facility.facility_id}>

                                        <td>
                                            {facility.facility_name}
                                        </td>

                                        <td>
                                            {money(
                                                facility.kpis
                                                    .total_expenditure
                                            )}
                                        </td>

                                        <td>
                                            {facility.kpis
                                                .budget_utilization_percent ==
                                                null
                                                ? "Unavailable"
                                                : `${number(
                                                    facility.kpis
                                                        .budget_utilization_percent
                                                )}%`}
                                        </td>

                                        <td>
                                            {money(
                                                facility.kpis
                                                    .predicted_30_day_expenditure
                                            )}
                                        </td>

                                        <td>
                                            <Badge
                                                value={
                                                    facility.kpis
                                                        .forecast_status
                                                }
                                            />
                                        </td>

                                        <td>
                                            {money(
                                                facility.kpis
                                                    .vendor_savings_opportunity
                                            )}
                                        </td>

                                        <td>
                                            {facility.kpis
                                                .illustrative_portfolio_roi ==
                                                null
                                                ? "Unavailable"
                                                : `${number(
                                                    facility.kpis
                                                        .illustrative_portfolio_roi
                                                )}%`}
                                        </td>

                                    </tr>
                                )
                            )}

                        </tbody>

                    </table>

                </div>

            </Panel>

        </>
    );
}


function RecommendationCard({ item }) {

    return (
        <article className="exec-recommendation">

            <div className="exec-rec-header">

                <div>
                    <h4>{item.title}</h4>

                    {item.facility_name && (
                        <small>{item.facility_name}</small>
                    )}
                </div>

                <Badge value={item.priority} />

            </div>

            <div className="exec-agent-tags">

                {(item.source_agents || []).map((agent) => (
                    <span key={agent}>{agent}</span>
                ))}

            </div>

            <p>{item.description}</p>

            <div className="exec-action">

                <strong>Recommended Action</strong>

                <p>{item.recommended_action}</p>

            </div>

            <div className="exec-rec-footer">

                <span>Human approval required</span>

                <Badge value={item.status || "PROPOSED"} />

            </div>

            <details>

                <summary>View supporting evidence</summary>

                <pre>
                    {JSON.stringify(item.evidence, null, 2)}
                </pre>

            </details>

        </article>
    );
}


function Recommendations({ data }) {

    const [priority, setPriority] = useState("ALL");

    const [facility, setFacility] = useState("ALL");

    const recommendations = (
        data.cross_agent_recommendations || []
    ).filter(
        (item) =>
            (priority === "ALL" ||
                item.priority === priority) &&
            (facility === "ALL" ||
                String(item.facility_id) === facility)
    );

    return (
        <>
            <div className="exec-heading">
                <h2>Cross-Agent Recommendations</h2>
                <p>
                    Prioritized management actions generated
                    from combined operational intelligence.
                </p>
            </div>

            <div className="exec-kpis">

                {["CRITICAL", "HIGH", "MEDIUM", "LOW"].map(
                    (level) => (
                        <Kpi
                            key={level}
                            label={`${level} Priority`}
                            value={number(
                                data.priority_summary?.[level]
                            )}
                        />
                    )
                )}

            </div>

            <div className="exec-toolbar">

                <select
                    value={priority}
                    onChange={(e) =>
                        setPriority(e.target.value)
                    }
                >
                    <option value="ALL">All Priorities</option>
                    <option value="CRITICAL">Critical</option>
                    <option value="HIGH">High</option>
                    <option value="MEDIUM">Medium</option>
                    <option value="LOW">Low</option>
                </select>

                <select
                    value={facility}
                    onChange={(e) =>
                        setFacility(e.target.value)
                    }
                >
                    <option value="ALL">All Facilities</option>

                    {(data.facilities || []).map((item) => (
                        <option
                            key={item.facility_id}
                            value={item.facility_id}
                        >
                            {item.facility_name}
                        </option>
                    ))}

                </select>

                <span>
                    {recommendations.length} recommendations
                </span>

            </div>

            {recommendations.map((item) => (
                <RecommendationCard
                    key={`${item.facility_id}-${item.recommendation_key}`}
                    item={item}
                />
            ))}

            {!recommendations.length && (
                <Empty>
                    No recommendations match the selected filters.
                </Empty>
            )}

        </>
    );
}


function CentralAssistant({ data, days }) {

    const [scope, setScope] = useState("campus");
    const [question, setQuestion] = useState("");
    const [messages, setMessages] = useState([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    const suggestions = [
        "Generate an executive summary of all five agents.",
        "Which operational risks require immediate attention?",
        "How can we reduce operating expenditure safely?",
        "Compare financial performance across facilities.",
        "What are the most important cross-agent recommendations?",
        "Evaluate telemetry quality and its operational impact.",
    ];

    async function submit(text) {

        const query = text.trim();

        if (!query || loading || query.length > 1000) {
            return;
        }

        const selectedScope = scope;

        setQuestion("");
        setError("");
        setLoading(true);

        setMessages((previous) => [
            ...previous,
            {
                role: "user",
                content: query,
            },
        ]);

        try {

            const response =
                selectedScope === "campus"
                    ? await api.askCampusAgent(query, days)
                    : await api.askFacilityAgent(
                        Number(selectedScope),
                        query,
                        days
                    );

            setMessages((previous) => [
                ...previous,
                {
                    role: "assistant",
                    content: response.answer,
                    mode: response.mode,
                    scope:
                        response.facility_name ||
                        "Campus-wide",
                },
            ]);

        } catch (err) {

            setError(err.message);

        } finally {

            setLoading(false);

        }
    }

    return (
        <>
            <div className="exec-heading">

                <h2>Central Facility AI Assistant</h2>

                <p>
                    Gemini-powered reasoning across Energy,
                    Maintenance, Occupancy, Security and Cost.
                </p>

            </div>

            <Notice>
                AI responses use demonstration data.
                Recommendations require human review.
                Each question is analyzed independently.
            </Notice>

            <Panel title="Ask the Central Intelligence Agent">

                <div className="exec-toolbar">

                    <select
                        value={scope}
                        disabled={loading}
                        onChange={(e) =>
                            setScope(e.target.value)
                        }
                    >
                        <option value="campus">
                            Campus-wide Intelligence
                        </option>

                        {(data.facilities || []).map(
                            (facility) => (
                                <option
                                    key={facility.facility_id}
                                    value={facility.facility_id}
                                >
                                    {facility.facility_name}
                                </option>
                            )
                        )}

                    </select>

                    <button
                        className="exec-button secondary"
                        disabled={loading}
                        onClick={() => {
                            setMessages([]);
                            setError("");
                        }}
                    >
                        Clear Chat
                    </button>

                </div>

                <div className="exec-suggestions">

                    {suggestions.map((text) => (
                        <button
                            key={text}
                            disabled={loading}
                            onClick={() => submit(text)}
                        >
                            {text}
                        </button>
                    ))}

                </div>

                <div className="exec-chat">

                    {!messages.length && (
                        <Empty>
                            Ask a facility-wide operational
                            or financial question to get started.
                        </Empty>
                    )}

                    {messages.map((message, index) => (
                        <div
                            key={index}
                            className={`exec-message ${message.role}`}
                        >

                            <div className="exec-message-label">

                                {message.role === "user"
                                    ? "You"
                                    : "Central AI Agent"}

                                {message.mode && (
                                    <Badge
                                        value={message.mode}
                                    />
                                )}

                            </div>

                            {message.scope && (
                                <small>{message.scope}</small>
                            )}

                            <ReactMarkdown>
                                {message.content}
                            </ReactMarkdown>

                        </div>
                    ))}

                    {loading && (
                        <div className="exec-loading">
                            Analyzing all five operational agents.
                            This may take a minute...
                        </div>
                    )}

                    {error && (
                        <div className="exec-error">
                            {error}
                        </div>
                    )}

                </div>

                <form
                    className="exec-ask"
                    onSubmit={(e) => {
                        e.preventDefault();
                        submit(question);
                    }}
                >

                    <textarea
                        value={question}
                        maxLength={1000}
                        disabled={loading}
                        placeholder="Ask about facility performance, risks, expenditure or optimization..."
                        onChange={(e) =>
                            setQuestion(e.target.value)
                        }
                    />

                    <button
                        className="exec-button"
                        disabled={
                            loading || !question.trim()
                        }
                        type="submit"
                    >
                        {loading ? "Analyzing..." : "Ask AI"}
                    </button>

                </form>

            </Panel>

        </>
    );
}

function Reports({ data, days }) {
    const facilities = data?.facilities || [];

    const [selectedFacility, setSelectedFacility] =
        useState(facilities[0]?.facility_id || "");

    return (
        <div style={{ padding: "24px 0" }}>
            <h2>Facility Intelligence Reports</h2>

            <p>
                Download comprehensive operational and
                financial intelligence reports in PDF format.
            </p>

            <div style={{
                display: "flex",
                gap: "16px",
                flexWrap: "wrap",
                marginTop: "24px"
            }}>
                <button
                    onClick={() => downloadCampusReport(days)}
                >
                    Download Campus Report
                </button>

                <select
                    value={selectedFacility}
                    onChange={(e) =>
                        setSelectedFacility(e.target.value)
                    }
                >
                    {facilities.map((facility) => (
                        <option
                            key={facility.facility_id}
                            value={facility.facility_id}
                        >
                            {facility.facility_name}
                        </option>
                    ))}
                </select>

                <button
                    disabled={!selectedFacility}
                    onClick={() =>
                        downloadFacilityReport(
                            selectedFacility,
                            days
                        )
                    }
                >
                    Download Facility Report
                </button>
            </div>
        </div>
    );
}
export default function ExecutiveDashboard({
    facilityId,
}) {

    const [tab, setTab] = useState("Campus Overview");
    const [days, setDays] = useState(30);
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [refresh, setRefresh] = useState(0);

    useEffect(() => {

        let active = true;

        setLoading(true);
        setError("");
        setData(null);

        api.getCampusAnalysis(days)
            .then((result) => {

                if (active) {
                    setData(result);
                }

            })
            .catch((err) => {

                if (active) {
                    setError(err.message);
                }

            })
            .finally(() => {

                if (active) {
                    setLoading(false);
                }

            });

        return () => {
            active = false;
        };

    }, [days, refresh]);

    return (
        <div className="exec-dashboard">

            <header className="exec-header">

                <div>

                    <h1>Executive Intelligence</h1>

                    <p>
                        Unified Agentic Facility Operations Platform
                    </p>

                </div>

                <span className="exec-demo">
                    Demonstration Data
                </span>

            </header>

            <div className="exec-tabs">

                {TABS.map((item) => (
                    <button
                        key={item}
                        className={
                            tab === item ? "active" : ""
                        }
                        onClick={() => setTab(item)}
                    >
                        {item}
                    </button>
                ))}

            </div>

            <div className="exec-toolbar exec-main-toolbar">

                <div>

                    <span>Analysis Period: </span>

                    <select
                        value={days}
                        disabled={loading}
                        onChange={(e) =>
                            setDays(Number(e.target.value))
                        }
                    >
                        <option value={7}>Last 7 Days</option>
                        <option value={30}>Last 30 Days</option>
                        <option value={60}>Last 60 Days</option>
                        <option value={90}>Last 90 Days</option>
                    </select>

                </div>

                <button
                    className="exec-button"
                    disabled={loading}
                    onClick={() =>
                        setRefresh((value) => value + 1)
                    }
                >
                    {loading ? "Analyzing..." : "Refresh Intelligence"}
                </button>

            </div>

            {loading && (
                <div className="exec-loading exec-large-loading">

                    <div className="exec-spinner" />

                    <h3>Collecting Facility Intelligence</h3>

                    <p>
                        Executing all five agents across
                        all connected facilities...
                    </p>

                </div>
            )}

            {error && (
                <div className="exec-error">

                    <p>{error}</p>

                    <button
                        className="exec-button"
                        onClick={() =>
                            setRefresh((value) => value + 1)
                        }
                    >
                        Retry
                    </button>

                </div>
            )}

            {!loading && !error && data && (
                <>

                    <div className="exec-timestamp">

                        Last analyzed:{" "}

                        {new Date(
                            data.analyzed_at
                        ).toLocaleString()}

                    </div>

                    {data.facilities_with_partial_analysis > 0 && (
                        <Notice>
                            Some agent analyses are unavailable.
                            Campus totals may be incomplete.
                        </Notice>
                    )}

                    {tab === "Campus Overview" && (
                        <CampusOverview data={data} />
                    )}

                    {tab === "Facility Intelligence" && (
                        <FacilityIntelligence
                            data={data}
                            facilityId={facilityId}
                        />
                    )}

                    {tab === "Agent Monitoring" && (
                        <AgentMonitoring data={data} />
                    )}

                    {tab === "Financial Intelligence" && (
                        <FinancialIntelligence data={data} />
                    )}

                    {tab === "Recommendations" && (
                        <Recommendations data={data} />
                    )}

                    {tab === "Central AI Assistant" && (
                        <CentralAssistant
                            data={data}
                            days={days}
                        />

                    )}
                    {tab === "Reports" && (
                        <Reports data={data} days={days} />
                    )}

                </>
            )}

        </div>
    );
}