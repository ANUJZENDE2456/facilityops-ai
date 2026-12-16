import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";

import {
    BarChart,
    Bar,
    LineChart,
    Line,
    PieChart,
    Pie,
    Cell,
    CartesianGrid,
    XAxis,
    YAxis,
    Tooltip,
    Legend,
    ResponsiveContainer,
} from "recharts";

import * as api from "../services/costService";
import "./CostDashboard.css";


const TABS = [
    "Cost Overview",
    "Expenditure Analytics",
    "Budget Compliance",
    "Vendor Management",
    "Forecast & Anomalies",
    "ROI Reports",
    "Recommendations",
    "AI Cost Agent",
];

const COLORS = [
    "#38bdf8",
    "#14b8a6",
    "#818cf8",
    "#f59e0b",
    "#f43f5e",
    "#a78bfa",
    "#22c55e",
    "#64748b",
];

const TIP = {
    background: "#ffffff",
    border: "1px solid #e2e8f0",
    borderRadius: 8,
    color: "#172033",
};

const CHIPS = [
    "Analyze our operational expenditure.",
    "Which budget categories are at risk?",
    "How can we optimize vendor contracts?",
    "Which investments offer the highest ROI?",
    "Predict expenditure for the next 30 days.",
    "Recommend the top cost-saving actions.",
];

const money = (value) =>
    value === null || value === undefined
        ? "N/A"
        : Number(value).toLocaleString("en-IN", {
            style: "currency",
            currency: "INR",
            maximumFractionDigits: 2,
        });

const number = (value, digits = 2) =>
    value === null || value === undefined
        ? "N/A"
        : Number(value).toLocaleString("en-IN", {
            maximumFractionDigits: digits,
        });

const percent = (value) =>
    value === null || value === undefined
        ? "N/A"
        : `${number(value)}%`;

const label = (value) =>
    String(value ?? "N/A").replaceAll("_", " ");

const compact = (value) =>
    Math.abs(value) >= 100000
        ? `${(value / 100000).toFixed(1)}L`
        : Math.abs(value) >= 1000
            ? `${(value / 1000).toFixed(0)}K`
            : value;


// ========================================
// SHARED COMPONENTS
// ========================================

function useLoad(fn, deps) {
    const [state, setState] = useState({
        data: null,
        loading: true,
        error: "",
    });

    useEffect(() => {
        let active = true;

        setState({
            data: null,
            loading: true,
            error: "",
        });

        Promise.resolve()
            .then(fn)
            .then((data) => {
                if (active) {
                    setState({
                        data,
                        loading: false,
                        error: "",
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


function Loading({ state }) {
    if (state.error) {
        return (
            <div className="cost-error">
                Could not load data: {state.error}
            </div>
        );
    }

    return (
        <div className="cost-loading">
            Analyzing financial intelligence...
        </div>
    );
}


function Kpi({ title, value, subtitle, tone = "" }) {
    return (
        <div className={`cost-kpi ${tone}`}>
            <span>{title}</span>
            <strong>{value}</strong>
            {subtitle && <small>{subtitle}</small>}
        </div>
    );
}


function Panel({ title, children }) {
    return (
        <section className="cost-panel">
            <h2>{title}</h2>
            {children}
        </section>
    );
}


function StatusBadge({ value }) {
    return (
        <span
            className={`cost-badge ${String(
                value ?? ""
            ).toLowerCase()}`}
        >
            {label(value)}
        </span>
    );
}


function Notice({ children }) {
    return (
        <div className="cost-notice">
            {children}
        </div>
    );
}


function DataTable({ columns, rows = [] }) {
    return (
        <div className="cost-table-wrap">
            <table className="cost-table">
                <thead>
                    <tr>
                        {columns.map((column) => (
                            <th key={column.title}>
                                {column.title}
                            </th>
                        ))}
                    </tr>
                </thead>

                <tbody>
                    {rows.map((row, index) => (
                        <tr key={index}>
                            {columns.map((column) => (
                                <td key={column.title}>
                                    {column.render
                                        ? column.render(row)
                                        : row[column.key] ?? "N/A"}
                                </td>
                            ))}
                        </tr>
                    ))}
                </tbody>
            </table>

            {rows.length === 0 && (
                <p className="cost-muted">
                    No records available.
                </p>
            )}
        </div>
    );
}


function TrendChart({
    data,
    xKey,
    series,
    type = "line",
    formatter = money,
    axisFormatter = compact,
}) {
    const ChartComponent =
        type === "bar" ? BarChart : LineChart;

    return (
        <ResponsiveContainer width="100%" height={290}>
            <ChartComponent data={data}>
                <CartesianGrid
                    stroke="#334155"
                    strokeDasharray="3 3"
                />

                <XAxis
                    dataKey={xKey}
                    stroke="#94a3b8"
                    fontSize={11}
                    minTickGap={30}
                />

                <YAxis
                    stroke="#94a3b8"
                    fontSize={11}
                    tickFormatter={axisFormatter}
                    width={65}
                />

                <Tooltip
                    contentStyle={TIP}
                    formatter={(value) => formatter(value)}
                />

                <Legend />

                {series.map((item, index) =>
                    type === "bar" ? (
                        <Bar
                            key={item.key}
                            dataKey={item.key}
                            name={item.name}
                            fill={COLORS[index % COLORS.length]}
                            radius={[4, 4, 0, 0]}
                        />
                    ) : (
                        <Line
                            key={item.key}
                            type="monotone"
                            dataKey={item.key}
                            name={item.name}
                            stroke={COLORS[index % COLORS.length]}
                            strokeWidth={2}
                            dot={false}
                            connectNulls={false}
                        />
                    )
                )}
            </ChartComponent>
        </ResponsiveContainer>
    );
}


function CategoryChart({ data }) {
    return (
        <ResponsiveContainer width="100%" height={300}>
            <PieChart>
                <Pie
                    data={data}
                    dataKey="total_cost"
                    nameKey="category"
                    innerRadius={65}
                    outerRadius={100}
                    paddingAngle={2}
                >
                    {data.map((row, index) => (
                        <Cell
                            key={row.category}
                            fill={COLORS[index % COLORS.length]}
                        />
                    ))}
                </Pie>

                <Tooltip
                    contentStyle={TIP}
                    formatter={(value) => money(value)}
                />

                <Legend />
            </PieChart>
        </ResponsiveContainer>
    );
}


function PeriodSelector({ days, setDays }) {
    return (
        <div className="cost-toolbar">
            <label>
                Analysis period
                <select
                    value={days}
                    onChange={(event) =>
                        setDays(Number(event.target.value))
                    }
                >
                    {[7, 14, 30, 60, 90, 180, 365].map(
                        (value) => (
                            <option key={value} value={value}>
                                Last {value} days
                            </option>
                        )
                    )}
                </select>
            </label>
        </div>
    );
}


// ========================================
// 1. COST OVERVIEW
// ========================================

function CostOverview({ facilityId }) {
    const [days, setDays] = useState(30);

    const state = useLoad(
        () => api.getFacilityAnalysis(facilityId, days),
        [facilityId, days]
    );

    return (
        <>
            <PeriodSelector
                days={days}
                setDays={setDays}
            />

            {!state.data ? (
                <Loading state={state} />
            ) : (
                <OverviewContent data={state.data} />
            )}
        </>
    );
}


function OverviewContent({ data }) {
    const k = data.kpis;

    return (
        <>
            <div className="cost-heading">
                <div>
                    <h2>{data.facility_name}</h2>
                    <p>Financial intelligence overview</p>
                </div>

                <StatusBadge value={data.financial_status} />
            </div>

            <div className="cost-kpis">
                <Kpi
                    title={`Expenditure (${data.period_days} days)`}
                    value={money(k.total_expenditure)}
                    subtitle={`${percent(
                        k.expenditure_change_percent
                    )} vs previous period`}
                />

                <Kpi
                    title="Average daily cost"
                    value={money(k.average_daily_cost)}
                    subtitle={`Highest cost: ${label(
                        k.highest_cost_category
                    )}`}
                />

                <Kpi
                    title="Monthly budget utilization"
                    value={percent(k.budget_utilization_percent)}
                    subtitle={`${k.at_risk_categories} categories at risk`}
                    tone="warning"
                />

                <Kpi
                    title="Expense anomalies"
                    value={number(k.expense_anomalies, 0)}
                    subtitle="Screening signals"
                    tone="danger"
                />

                <Kpi
                    title="Vendor savings potential"
                    value={money(k.vendor_savings_opportunity)}
                    subtitle="Illustrative monthly estimate"
                    tone="positive"
                />

                <Kpi
                    title="30-day forecast"
                    value={money(k.predicted_30_day_expenditure)}
                    subtitle={label(k.forecast_status)}
                />

                <Kpi
                    title="Projected portfolio ROI"
                    value={percent(k.illustrative_portfolio_roi)}
                    subtitle="Not realized returns"
                    tone="positive"
                />

                <Kpi
                    title="Generated recommendations"
                    value={data.total_recommendations}
                    subtitle="Human review required"
                />
            </div>

            {data.forecast.status === "STALE_HISTORY" && (
                <Notice>
                    Forecast history is stale. Predictions begin
                    after the last recorded expense date.
                </Notice>
            )}

            <div className="cost-two">
                <Panel title="Expenditure by category">
                    <CategoryChart
                        data={data.expenditure.category_breakdown}
                    />
                </Panel>

                <Panel title="Daily expenditure trend">
                    <TrendChart
                        data={data.expenditure.daily_trends}
                        xKey="date"
                        series={[
                            {
                                key: "total_cost",
                                name: "Daily expenditure",
                            },
                        ]}
                    />
                </Panel>
            </div>

            <Panel title="Priority recommendations">
                {data.recommendations.slice(0, 5).map(
                    (row) => (
                        <div
                            className="cost-rec"
                            key={row.recommendation_key}
                        >
                            <div className="cost-rec-head">
                                <strong>{row.title}</strong>
                                <StatusBadge value={row.priority} />
                            </div>

                            <p>{row.description}</p>

                            {row.estimated_monthly_savings > 0 && (
                                <small className="cost-positive">
                                    Estimated monthly savings:{" "}
                                    {money(row.estimated_monthly_savings)}
                                </small>
                            )}
                        </div>
                    )
                )}
            </Panel>
        </>
    );
}


// ========================================
// 2. EXPENDITURE ANALYTICS
// ========================================

function ExpenditureAnalytics({ facilityId }) {
    const [days, setDays] = useState(30);

    const state = useLoad(
        () =>
            Promise.all([
                api.getExpenditure(facilityId, days),
                api.getMonthlyTrends(facilityId, 12),
            ]),
        [facilityId, days]
    );

    return (
        <>
            <PeriodSelector days={days} setDays={setDays} />

            {!state.data ? (
                <Loading state={state} />
            ) : (
                <ExpenditureContent data={state.data} />
            )}
        </>
    );
}


function ExpenditureContent({ data }) {
    const [expense, monthly] = data;

    return (
        <>
            <div className="cost-kpis">
                <Kpi
                    title="Total expenditure"
                    value={money(expense.total_expenditure)}
                />

                <Kpi
                    title="Previous period"
                    value={money(expense.previous_period_expenditure)}
                />

                <Kpi
                    title="Expenditure change"
                    value={percent(expense.expenditure_change_percent)}
                />

                <Kpi
                    title="Highest daily expenditure"
                    value={money(expense.highest_daily_cost)}
                />

                <Kpi
                    title="Expense records"
                    value={expense.total_expenses}
                />

                <Kpi
                    title="Data coverage"
                    value={`${expense.days_with_expenses}/${expense.period_days} days`}
                />
            </div>

            <Notice>
                Analysis period: {expense.start_date} to{" "}
                {expense.end_date}. Expenditure includes synthetic
                records and telemetry-derived estimates.
            </Notice>

            <Panel title="Daily operational expenditure">
                <TrendChart
                    data={expense.daily_trends}
                    xKey="date"
                    series={[
                        { key: "total_cost", name: "Expenditure" },
                    ]}
                />
            </Panel>

            <Panel title="Monthly expenditure — last 12 completed months">
                <TrendChart
                    data={monthly.monthly_trends}
                    xKey="month"
                    type="bar"
                    series={[
                        {
                            key: "total_expenditure",
                            name: "Monthly expenditure",
                        },
                    ]}
                />
            </Panel>

            <div className="cost-two">
                <Panel title="Category distribution">
                    <CategoryChart data={expense.category_breakdown} />
                </Panel>

                <Panel title="Expense source breakdown">
                    <DataTable
                        rows={expense.source_breakdown}
                        columns={[
                            { title: "Source", key: "source" },
                            {
                                title: "Amount",
                                render: (r) => money(r.total_cost),
                            },
                            {
                                title: "Share",
                                render: (r) => percent(r.percentage),
                            },
                        ]}
                    />
                </Panel>
            </div>

            <Panel title="Category expenditure details">
                <DataTable
                    rows={expense.category_breakdown}
                    columns={[
                        {
                            title: "Category",
                            render: (r) => label(r.category),
                        },
                        {
                            title: "Total expenditure",
                            render: (r) => money(r.total_cost),
                        },
                        {
                            title: "Records",
                            key: "expense_count",
                        },
                        {
                            title: "Share",
                            render: (r) => percent(r.percentage),
                        },
                    ]}
                />
            </Panel>
        </>
    );
}


// ========================================
// 3. BUDGET COMPLIANCE
// ========================================

function BudgetCompliance({ facilityId }) {
    const [period, setPeriod] = useState(() =>
        new Intl.DateTimeFormat("en-CA", {
            timeZone: "Asia/Kolkata",
            year: "numeric",
            month: "2-digit",
        })
            .formatToParts(new Date())
            .filter((part) =>
                ["year", "month"].includes(part.type)
            )
            .reduce((result, part) => {
                result[part.type] = part.value;
                return result;
            }, {})
    );

    const state = useLoad(
        () =>
            api.getBudgetCompliance(
                facilityId,
                Number(period.year),
                Number(period.month)
            ),
        [facilityId, period.year, period.month]
    );

    return (
        <>
            <div className="cost-toolbar">
                <label>
                    Budget month
                    <input
                        type="month"
                        value={`${period.year}-${period.month}`}
                        onChange={(event) => {
                            if (!event.target.value) return;

                            const [year, month] =
                                event.target.value.split("-");

                            setPeriod({ year, month });
                        }}
                    />
                </label>
            </div>

            {!state.data ? (
                <Loading state={state} />
            ) : (
                <BudgetContent data={state.data} />
            )}
        </>
    );
}


function BudgetContent({ data }) {
    return (
        <>
            <div className="cost-kpis">
                <Kpi
                    title="Allocated budget"
                    value={money(data.total_budget)}
                />

                <Kpi
                    title="Recorded expenditure"
                    value={money(data.total_actual_expenditure)}
                />

                <Kpi
                    title="Remaining budget"
                    value={money(data.remaining_budget)}
                    tone={data.remaining_budget < 0 ? "danger" : "positive"}
                />

                <Kpi
                    title="Budget utilization"
                    value={percent(data.budget_utilization_percent)}
                />

                <Kpi
                    title="Over-budget categories"
                    value={data.over_budget_categories}
                    tone="danger"
                />

                <Kpi
                    title="At-risk categories"
                    value={data.at_risk_categories}
                    tone="warning"
                />
            </div>

            <Notice>
                Budget period: {data.year}-
                {String(data.month).padStart(2, "0")}.{" "}
                {data.elapsed_days} of {data.days_in_month} days
                elapsed. Projected overruns are estimates, not
                confirmed violations.
            </Notice>

            <Panel title="Budget vs actual vs projected expenditure">
                <TrendChart
                    data={data.categories}
                    xKey="category"
                    type="bar"
                    series={[
                        { key: "budget_amount", name: "Budget" },
                        { key: "actual_expenditure", name: "Recorded" },
                        {
                            key: "projected_month_end_cost",
                            name: "Projected",
                        },
                    ]}
                />
            </Panel>

            <Panel title="Category budget compliance">
                <DataTable
                    rows={data.categories}
                    columns={[
                        {
                            title: "Category",
                            render: (r) => label(r.category),
                        },
                        {
                            title: "Budget",
                            render: (r) => money(r.budget_amount),
                        },
                        {
                            title: "Recorded",
                            render: (r) => money(r.actual_expenditure),
                        },
                        {
                            title: "Remaining",
                            render: (r) => money(r.remaining_budget),
                        },
                        {
                            title: "Projected",
                            render: (r) => money(r.projected_month_end_cost),
                        },
                        {
                            title: "Utilization",
                            render: (r) => (
                                <div className="cost-progress-cell">
                                    <span>{percent(r.utilization_percent)}</span>
                                    <div className="cost-progress">
                                        <div
                                            style={{
                                                width: `${Math.min(
                                                    100,
                                                    Math.max(0, r.utilization_percent ?? 0)
                                                )}%`,
                                                background:
                                                    r.utilization_percent > 100
                                                        ? "#f43f5e"
                                                        : r.utilization_percent >= 80
                                                            ? "#f59e0b"
                                                            : "#14b8a6",
                                            }}
                                        />
                                    </div>
                                </div>
                            ),
                        },
                        {
                            title: "Status",
                            render: (r) => <StatusBadge value={r.status} />,
                        },
                    ]}
                />
            </Panel>

            {data.unbudgeted_expenses.length > 0 && (
                <Panel title="Unbudgeted expenditure">
                    <DataTable
                        rows={data.unbudgeted_expenses}
                        columns={[
                            { title: "Category", key: "category" },
                            {
                                title: "Amount",
                                render: (r) => money(r.actual_expenditure),
                            },
                        ]}
                    />
                </Panel>
            )}
        </>
    );
}


// ========================================
// 4. VENDOR MANAGEMENT
// ========================================

function VendorManagement({ facilityId }) {
    const state = useLoad(
        () =>
            Promise.all([
                api.getVendors(facilityId),
                api.getVendorExpenditure(facilityId),
            ]),
        [facilityId]
    );

    if (!state.data) return <Loading state={state} />;

    const [data, expenditure] = state.data;

    return (
        <>
            <div className="cost-kpis">
                <Kpi
                    title="Total vendors"
                    value={data.total_vendors}
                />

                <Kpi
                    title="Active contracts"
                    value={data.active_contracts}
                />

                <Kpi
                    title="Monthly contract cost"
                    value={money(data.total_monthly_contract_cost)}
                />

                <Kpi
                    title="Average performance score"
                    value={`${number(data.average_vendor_score)}/100`}
                />

                <Kpi
                    title="Average utilization"
                    value={percent(data.average_utilization)}
                />

                <Kpi
                    title="Underutilized contracts"
                    value={data.underutilized_contracts}
                    tone="warning"
                />

                <Kpi
                    title="Low SLA contracts"
                    value={data.low_sla_contracts}
                    tone="danger"
                />

                <Kpi
                    title="Monthly savings opportunity"
                    value={money(data.estimated_monthly_savings)}
                    tone="positive"
                />
            </div>

            <Notice>
                Savings are illustrative negotiation estimates.
                Mandatory security, safety and service levels
                must be maintained.
            </Notice>

            <Panel title="Vendor performance comparison">
                <TrendChart
                    data={data.contracts.filter((r) => r.is_active)}
                    xKey="vendor_name"
                    type="bar"
                    formatter={(value) => number(value)}
                    axisFormatter={(value) => value}
                    series={[
                        { key: "performance_score", name: "Score" },
                        { key: "sla_compliance", name: "SLA %" },
                        { key: "utilization_percent", name: "Utilization %" },
                    ]}
                />
            </Panel>

            <Panel title="Vendor contract management">
                <DataTable
                    rows={data.contracts}
                    columns={[
                        { title: "Vendor", key: "vendor_name" },
                        {
                            title: "Service",
                            render: (r) => label(r.service_type),
                        },
                        {
                            title: "Monthly cost",
                            render: (r) => money(r.monthly_cost),
                        },
                        {
                            title: "SLA",
                            render: (r) => percent(r.sla_compliance),
                        },
                        {
                            title: "Utilization",
                            render: (r) => percent(r.utilization_percent),
                        },
                        {
                            title: "Rating",
                            render: (r) => `${r.performance_rating}/5`,
                        },
                        {
                            title: "Score",
                            key: "performance_score",
                        },
                        {
                            title: "Performance",
                            render: (r) => (
                                <StatusBadge value={r.classification} />
                            ),
                        },
                        {
                            title: "Contract status",
                            render: (r) => (
                                <StatusBadge
                                    value={r.is_active ? "ACTIVE" : r.status}
                                />
                            ),
                        },
                        {
                            title: "Potential savings",
                            render: (r) => money(r.estimated_monthly_savings),
                        },
                    ]}
                />
            </Panel>

            <Panel title="Vendor expenditure — last 30 days">
                <DataTable
                    rows={expenditure.vendors}
                    columns={[
                        { title: "Vendor", key: "vendor_name" },
                        { title: "Category", key: "service_category" },
                        {
                            title: "Expenditure",
                            render: (r) => money(r.total_expenditure),
                        },
                        { title: "Records", key: "expense_count" },
                    ]}
                />
            </Panel>

            <Panel title="Vendor optimization recommendations">
                {data.recommendations.map((row, index) => (
                    <div className="cost-rec" key={index}>
                        <div className="cost-rec-head">
                            <strong>{row.title}</strong>
                            <StatusBadge value={row.priority} />
                        </div>

                        <small>{row.vendor_name}</small>
                        <p>{row.description}</p>

                        {row.estimated_monthly_savings > 0 && (
                            <small className="cost-positive">
                                Estimated savings:{" "}
                                {money(row.estimated_monthly_savings)}/month
                            </small>
                        )}
                    </div>
                ))}
            </Panel>
        </>
    );
}


// ========================================
// 5. ML FORECAST AND ANOMALIES
// ========================================

function MLIntelligence({ facilityId }) {
    const [days, setDays] = useState(30);

    const anomalyState = useLoad(
        () => api.getAnomalies(facilityId, days),
        [facilityId, days]
    );

    const forecastState = useLoad(
        () => api.getForecast(facilityId, 30),
        [facilityId]
    );

    return (
        <>
            <ForecastContent state={forecastState} />

            <PeriodSelector days={days} setDays={setDays} />

            <AnomalyContent state={anomalyState} />
        </>
    );
}


function ForecastContent({ state }) {
    if (!state.data) return <Loading state={state} />;

    const data = state.data;

    return (
        <>
            <div className="cost-heading">
                <h2>Random Forest Expenditure Forecast</h2>
                <StatusBadge value={data.status} />
            </div>

            {data.status === "STALE_HISTORY" && (
                <Notice>
                    Latest ledger date: {data.latest_expense_date}.
                    Data is {data.data_age_days} days behind the
                    expected date. This is not a live forecast.
                </Notice>
            )}

            <div className="cost-kpis">
                <Kpi
                    title="Predicted 30-day expenditure"
                    value={money(data.predicted_total_expenditure)}
                />

                <Kpi
                    title="Predicted daily average"
                    value={money(data.predicted_average_daily_cost)}
                />

                <Kpi
                    title="Historical expenditure"
                    value={money(data.historical_period_expenditure)}
                />

                <Kpi
                    title="Predicted change"
                    value={percent(data.predicted_change_percent)}
                />
            </div>

            <Panel title="Predicted daily expenditure">
                <p className="cost-muted">
                    {data.forecast_start ?? "N/A"} to{" "}
                    {data.forecast_end ?? "N/A"}
                </p>

                <TrendChart
                    data={data.forecasts ?? []}
                    xKey="expense_date"
                    series={[
                        {
                            key: "predicted_cost",
                            name: "Predicted expenditure",
                        },
                    ]}
                />
            </Panel>

            {data.model_metrics && (
                <Panel title="Forecast model evaluation">
                    <MetricTable metrics={data.model_metrics} />
                </Panel>
            )}
        </>
    );
}


function MetricTable({ metrics }) {
    function flatten(object, prefix = "") {
        return Object.entries(object ?? {}).flatMap(
            ([key, value]) => {
                const name = prefix ? `${prefix} / ${key}` : key;

                return value &&
                    typeof value === "object" &&
                    !Array.isArray(value)
                    ? flatten(value, name)
                    : [{
                        metric: name,
                        value:
                            typeof value === "object"
                                ? JSON.stringify(value)
                                : value,
                    }];
            }
        );
    }

    return (
        <DataTable
            rows={flatten(metrics)}
            columns={[
                {
                    title: "Metric",
                    render: (r) => label(r.metric),
                },
                {
                    title: "Value",
                    render: (r) =>
                        typeof r.value === "number"
                            ? number(r.value, 4)
                            : String(r.value ?? "N/A"),
                },
            ]}
        />
    );
}


function AnomalyContent({ state }) {
    if (!state.data) return <Loading state={state} />;

    const data = state.data;

    return (
        <>
            <div className="cost-heading">
                <h2>Isolation Forest Expense Anomalies</h2>
                <StatusBadge value={data.status} />
            </div>

            <div className="cost-kpis">
                <Kpi
                    title="Analyzed expenses"
                    value={data.total_expenses}
                />

                <Kpi
                    title="Detected anomalies"
                    value={data.total_anomalies}
                    tone="danger"
                />

                <Kpi
                    title="Anomaly rate"
                    value={percent(data.anomaly_rate)}
                />

                <Kpi
                    title="Flagged expenditure"
                    value={money(data.flagged_expenditure)}
                    tone="warning"
                />
            </div>

            <Notice>
                Anomalies are unusual expense screening signals,
                not confirmed fraud or recoverable savings.
            </Notice>

            <Panel title="Flagged expense records">
                <DataTable
                    rows={data.anomalies ?? []}
                    columns={[
                        { title: "Date", key: "expense_date" },
                        { title: "Category", key: "category" },
                        {
                            title: "Amount",
                            render: (r) => money(r.amount),
                        },
                        {
                            title: "Typical cost",
                            render: (r) => money(r.typical_category_cost),
                        },
                        {
                            title: "Cost ratio",
                            render: (r) => `${r.cost_ratio}x`,
                        },
                        {
                            title: "Anomaly score",
                            key: "anomaly_score",
                        },
                        {
                            title: "Severity",
                            render: (r) => <StatusBadge value={r.severity} />,
                        },
                        { title: "Description", key: "description" },
                    ]}
                />
            </Panel>

            {data.model_metrics && (
                <Panel title="Anomaly model evaluation">
                    <MetricTable metrics={data.model_metrics} />
                </Panel>
            )}
        </>
    );
}


// ========================================
// 6. ROI REPORTS
// ========================================

function ROIReports({ facilityId }) {
    const [selectedId, setSelectedId] = useState("");

    const state = useLoad(
        () => api.getROI(facilityId),
        [facilityId]
    );

    if (!state.data) return <Loading state={state} />;

    const data = state.data;

    const selected =
        data.investments.find(
            (row) => String(row.investment_id) === selectedId
        ) ?? data.investments[0];

    return (
        <>
            <div className="cost-kpis">
                <Kpi
                    title="Planned investment"
                    value={money(data.total_planned_investment)}
                />

                <Kpi
                    title="Projected annual savings"
                    value={money(data.illustrative_annual_savings)}
                    tone="positive"
                />

                <Kpi
                    title="Projected annual net benefit"
                    value={money(data.illustrative_annual_net_benefit)}
                    tone="positive"
                />

                <Kpi
                    title="Illustrative annual ROI"
                    value={percent(data.illustrative_annual_roi_percent)}
                    tone="positive"
                />

                <Kpi
                    title="High-value investments"
                    value={data.high_value_investments}
                />

                <Kpi
                    title="Reported actual savings"
                    value={
                        data.actual_savings_records === 0
                            ? "Not recorded"
                            : money(data.total_reported_actual_savings)
                    }
                />
            </div>

            <Notice>{data.portfolio_note}</Notice>

            <Panel title="Investment ROI comparison">
                <TrendChart
                    data={data.investments}
                    xKey="investment_name"
                    type="bar"
                    formatter={percent}
                    axisFormatter={(value) => `${value}%`}
                    series={[
                        {
                            key: "expected_roi_percent",
                            name: "Projected ROI",
                        },
                    ]}
                />
            </Panel>

            <Panel title="Investment opportunity ranking">
                <DataTable
                    rows={data.investments}
                    columns={[
                        {
                            title: "Investment",
                            key: "investment_name",
                        },
                        {
                            title: "Initial cost",
                            render: (r) => money(r.investment_amount),
                        },
                        {
                            title: "Monthly savings",
                            render: (r) => money(r.expected_monthly_savings),
                        },
                        {
                            title: "Projected savings",
                            render: (r) => money(r.projected_total_savings),
                        },
                        {
                            title: "ROI",
                            render: (r) => percent(r.expected_roi_percent),
                        },
                        {
                            title: "Payback",
                            render: (r) =>
                                r.payback_months == null
                                    ? "N/A"
                                    : `${r.payback_months} months`,
                        },
                        {
                            title: "Classification",
                            render: (r) => (
                                <StatusBadge value={r.classification} />
                            ),
                        },
                        {
                            title: "Status",
                            render: (r) => <StatusBadge value={r.status} />,
                        },
                    ]}
                />
            </Panel>

            {selected && (
                <Panel title="Investment cash flow analysis">
                    <div className="cost-toolbar">
                        <label>
                            Select investment
                            <select
                                value={selected.investment_id}
                                onChange={(event) =>
                                    setSelectedId(event.target.value)
                                }
                            >
                                {data.investments.map((row) => (
                                    <option
                                        key={row.investment_id}
                                        value={row.investment_id}
                                    >
                                        {row.investment_name}
                                    </option>
                                ))}
                            </select>
                        </label>
                    </div>

                    <div className="cost-kpis">
                        <Kpi
                            title="Investment"
                            value={money(selected.investment_amount)}
                        />

                        <Kpi
                            title="Projected ROI"
                            value={percent(selected.expected_roi_percent)}
                        />

                        <Kpi
                            title="Payback period"
                            value={
                                selected.payback_months == null
                                    ? "N/A"
                                    : `${selected.payback_months} months`
                            }
                        />
                    </div>

                    <TrendChart
                        data={selected.cash_flow}
                        xKey="month"
                        series={[
                            {
                                key: "cumulative_savings",
                                name: "Cumulative savings",
                            },
                            {
                                key: "cumulative_net_benefit",
                                name: "Net benefit",
                            },
                        ]}
                    />
                </Panel>
            )}
        </>
    );
}


// ========================================
// 7. RECOMMENDATION MANAGEMENT
// ========================================

const TRANSITIONS = {
    PROPOSED: ["APPROVED", "REJECTED"],
    APPROVED: ["IN_PROGRESS"],
    IN_PROGRESS: ["IMPLEMENTED"],
    IMPLEMENTED: [],
    REJECTED: [],
};


function RecommendationManagement({ facilityId }) {
    const [status, setStatus] = useState("");
    const [priority, setPriority] = useState("");
    const [refresh, setRefresh] = useState(0);
    const [busy, setBusy] = useState(false);
    const [message, setMessage] = useState("");
    const [error, setError] = useState("");
    const [decision, setDecision] = useState(null);
    const [notes, setNotes] = useState("");

    const state = useLoad(
        () =>
            api.getRecommendations(facilityId, {
                status,
                priority,
            }),
        [facilityId, status, priority, refresh]
    );

    async function generate() {
        setBusy(true);
        setError("");
        setMessage("");

        try {
            const result = await api.generateRecommendations(
                facilityId,
                30
            );

            setMessage(
                `${result.created_recommendations} new recommendations, ` +
                `${result.duplicate_recommendations} existing records.`
            );

            setRefresh((value) => value + 1);
        } catch (err) {
            setError(err.message);
        } finally {
            setBusy(false);
        }
    }

    async function submitDecision(event) {
        event.preventDefault();

        if (!decision || !notes.trim() || busy) return;

        setBusy(true);
        setError("");
        setMessage("");

        try {
            await api.updateRecommendationStatus(
                decision.id,
                decision.status,
                notes.trim()
            );

            setMessage(
                `Recommendation updated to ${decision.status}.`
            );

            setDecision(null);
            setNotes("");
            setRefresh((value) => value + 1);
        } catch (err) {
            setError(err.message);
        } finally {
            setBusy(false);
        }
    }

    return (
        <>
            <Notice>
                Demonstration approval workflow. All financial
                changes require authorized human review.
                Implementation status does not establish actual savings.
            </Notice>

            <div className="cost-toolbar">
                <label>
                    Status
                    <select
                        value={status}
                        onChange={(event) => setStatus(event.target.value)}
                    >
                        <option value="">All statuses</option>

                        {Object.keys(TRANSITIONS).map((value) => (
                            <option key={value} value={value}>
                                {label(value)}
                            </option>
                        ))}
                    </select>
                </label>

                <label>
                    Priority
                    <select
                        value={priority}
                        onChange={(event) => setPriority(event.target.value)}
                    >
                        <option value="">All priorities</option>

                        {["CRITICAL", "HIGH", "MEDIUM", "LOW"].map(
                            (value) => (
                                <option key={value} value={value}>
                                    {value}
                                </option>
                            )
                        )}
                    </select>
                </label>

                <button
                    className="cost-button"
                    disabled={busy}
                    onClick={generate}
                >
                    {busy ? "Processing..." : "Generate Recommendations"}
                </button>
            </div>

            {message && (
                <div className="cost-success">{message}</div>
            )}

            {error && <div className="cost-error">{error}</div>}

            {decision && (
                <Panel title="Confirm recommendation decision">
                    <form
                        className="cost-decision"
                        onSubmit={submitDecision}
                    >
                        <strong>{decision.title}</strong>

                        <p>
                            New status:{" "}
                            <StatusBadge value={decision.status} />
                        </p>

                        <label>
                            Decision notes
                            <textarea
                                required
                                maxLength={2000}
                                rows={4}
                                value={notes}
                                onChange={(event) =>
                                    setNotes(event.target.value)
                                }
                                placeholder="Explain the reason for this decision..."
                            />
                        </label>

                        <div className="cost-actions">
                            <button
                                type="submit"
                                className="cost-button"
                                disabled={busy || !notes.trim()}
                            >
                                Confirm Decision
                            </button>

                            <button
                                type="button"
                                disabled={busy}
                                className="cost-button secondary"
                                onClick={() => {
                                    setDecision(null);
                                    setNotes("");
                                }}
                            >
                                Cancel
                            </button>
                        </div>
                    </form>
                </Panel>
            )}

            {!state.data ? (
                <Loading state={state} />
            ) : (
                <>
                    <div className="cost-kpis">
                        <Kpi
                            title="Total recommendations"
                            value={state.data.total_recommendations}
                        />

                        <Kpi
                            title="Proposed"
                            value={state.data.proposed}
                            tone="warning"
                        />

                        <Kpi
                            title="Approved"
                            value={state.data.approved}
                        />

                        <Kpi
                            title="In progress"
                            value={state.data.in_progress}
                        />

                        <Kpi
                            title="Implemented"
                            value={state.data.implemented}
                            tone="positive"
                        />

                        <Kpi
                            title="Rejected"
                            value={state.data.rejected}
                        />
                    </div>

                    <Panel
                        title={`Recommendations (${state.data.filtered_recommendations})`}
                    >
                        {state.data.recommendations.map((row) => (
                            <div
                                className="cost-rec"
                                key={row.recommendation_id}
                            >
                                <div className="cost-rec-head">
                                    <strong>{row.title}</strong>

                                    <div className="cost-actions">
                                        <StatusBadge value={row.priority} />
                                        <StatusBadge value={row.status} />
                                    </div>
                                </div>

                                <small>
                                    #{row.recommendation_id} |{" "}
                                    {label(row.category)} |{" "}
                                    {row.source_agent} Agent
                                </small>

                                <p>{row.description}</p>

                                <div className="cost-rec-finance">
                                    <span>
                                        Estimated monthly savings:{" "}
                                        <strong>
                                            {money(row.estimated_monthly_savings)}
                                        </strong>
                                    </span>

                                    <span>
                                        Implementation cost:{" "}
                                        <strong>
                                            {money(row.implementation_cost)}
                                        </strong>
                                    </span>
                                </div>

                                <details>
                                    <summary>Evidence and decision history</summary>

                                    <pre>
                                        {JSON.stringify(row.evidence, null, 2)}
                                    </pre>
                                </details>

                                <div className="cost-actions">
                                    {(TRANSITIONS[row.status] ?? []).map(
                                        (nextStatus) => (
                                            <button
                                                key={nextStatus}
                                                disabled={busy}
                                                className={`cost-button ${nextStatus === "REJECTED"
                                                        ? "reject"
                                                        : ""
                                                    }`}
                                                onClick={() => {
                                                    setDecision({
                                                        id: row.recommendation_id,
                                                        title: row.title,
                                                        status: nextStatus,
                                                    });

                                                    setNotes("");
                                                }}
                                            >
                                                {label(nextStatus)}
                                            </button>
                                        )
                                    )}
                                </div>
                            </div>
                        ))}

                        {state.data.recommendations.length === 0 && (
                            <p className="cost-muted">
                                No recommendations match these filters.
                            </p>
                        )}
                    </Panel>
                </>
            )}
        </>
    );
}


// ========================================
// 8. GEMINI COST AI AGENT
// ========================================

function CostAIAgent({ facilityId }) {
    const [question, setQuestion] = useState("");
    const [messages, setMessages] = useState([]);
    const [busy, setBusy] = useState(false);

    async function send(text) {
        const value = text.trim();

        if (!value || busy || value.length > 1000) return;

        setQuestion("");
        setBusy(true);

        setMessages((previous) => [
            ...previous,
            { role: "user", text: value },
        ]);

        try {
            const result = await api.askAgent(
                facilityId,
                value,
                30
            );

            setMessages((previous) => [
                ...previous,
                {
                    role: "agent",
                    text: result.answer,
                    mode: result.mode,
                    note: result.note,
                },
            ]);
        } catch (error) {
            setMessages((previous) => [
                ...previous,
                {
                    role: "agent",
                    text: `Unable to answer: ${error.message}`,
                    mode: "error",
                },
            ]);
        } finally {
            setBusy(false);
        }
    }

    return (
        <Panel title="AI Cost Optimization Agent">
            <p className="cost-muted">
                Ask questions about operational expenditure,
                budget compliance, vendors, ML forecasts and ROI.
                The agent analyzes the selected facility's data.
            </p>

            <Notice>
                AI-generated financial insights require validation.
                This assistant cannot approve or execute changes.
            </Notice>

            <div className="cost-chips">
                {CHIPS.map((chip) => (
                    <button
                        key={chip}
                        disabled={busy}
                        onClick={() => send(chip)}
                    >
                        {chip}
                    </button>
                ))}
            </div>

            <div className="cost-chat-messages">
                {messages.length === 0 && (
                    <div className="cost-chat-empty">
                        <h3>Financial Intelligence Assistant</h3>
                        <p>
                            Ask a question or select a suggested prompt
                            to begin.
                        </p>
                    </div>
                )}

                {messages.map((message, index) => (
                    <div
                        key={index}
                        className={`cost-message ${message.role}`}
                    >
                        <div className="cost-bubble">
                            {message.role === "agent" ? (
                                <ReactMarkdown>
                                    {message.text}
                                </ReactMarkdown>
                            ) : (
                                message.text
                            )}
                        </div>

                        {message.mode && (
                            <small className="cost-muted">
                                {message.mode === "gemini"
                                    ? "Powered by Gemini"
                                    : message.mode === "rules"
                                        ? "Deterministic financial analytics"
                                        : "Request failed"}
                            </small>
                        )}

                        {message.note && (
                            <small className="cost-muted">
                                {message.note}
                            </small>
                        )}
                    </div>
                ))}

                {busy && (
                    <div className="cost-message agent">
                        <div className="cost-bubble">
                            Analyzing financial data...
                        </div>
                    </div>
                )}
            </div>

            <form
                className="cost-ask"
                onSubmit={(event) => {
                    event.preventDefault();
                    send(question);
                }}
            >
                <input
                    value={question}
                    maxLength={1000}
                    onChange={(event) =>
                        setQuestion(event.target.value)
                    }
                    placeholder="Ask about costs, vendors, budgets or ROI..."
                />

                <button
                    className="cost-button"
                    disabled={busy || !question.trim()}
                    type="submit"
                >
                    {busy ? "Analyzing..." : "Ask Agent"}
                </button>
            </form>
        </Panel>
    );
}


// ========================================
// MAIN DASHBOARD
// ========================================

export default function CostDashboard({ facilityId }) {
    const [tab, setTab] = useState(TABS[0]);

    const components = {
        "Cost Overview": CostOverview,
        "Expenditure Analytics": ExpenditureAnalytics,
        "Budget Compliance": BudgetCompliance,
        "Vendor Management": VendorManagement,
        "Forecast & Anomalies": MLIntelligence,
        "ROI Reports": ROIReports,
        "Recommendations": RecommendationManagement,
        "AI Cost Agent": CostAIAgent,
    };

    const ActiveComponent = components[tab];

    return (
        <div className="cost-dashboard">
            <div className="cost-module-header">
                <h1>Cost Optimization Intelligence</h1>

                <p>
                    Operational expenditure, financial forecasting,
                    budget compliance and resource optimization.
                </p>
            </div>

            <div className="cost-tabs">
                {TABS.map((item) => (
                    <button
                        key={item}
                        className={tab === item ? "active" : ""}
                        onClick={() => setTab(item)}
                    >
                        {item}
                    </button>
                ))}
            </div>

            <div className="cost-demo-label">
                Demonstration financial data · INR ·
                Human approval required
            </div>

            <ActiveComponent
                key={`${facilityId}-${tab}`}
                facilityId={facilityId}
            />
        </div>
    );
}