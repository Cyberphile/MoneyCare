import React, { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatCompactINR, formatINR } from "../utils/formatters";

const PIE_COLORS = ["#0e7c66", "#1f9c77", "#2bb48d", "#66c2a4", "#9fd9c9", "#c6ebe2"];

export function AnalyticsDashboard({ analytics }) {
  const [lastFiveOnly, setLastFiveOnly] = useState(true);
  const safeAnalytics = analytics || {};
  const dist = safeAnalytics.spending_distribution || [];
  const savingsTrend = safeAnalytics.savings_vs_expenses_trend || [];

  const scoreTrendAll = useMemo(
    () =>
      (safeAnalytics.score_trend || []).map((row) => ({
        ...row,
        ts: row.created_at.slice(5, 16),
      })),
    [safeAnalytics.score_trend]
  );

  const scoreTrend = lastFiveOnly ? scoreTrendAll.slice(-5) : scoreTrendAll;

  if (!analytics) return null;

  return (
    <section className="card">
      <h2>Financial Analytics Dashboard</h2>

      <h3>Spending Distribution</h3>
      {!dist.length ? <p className="small-text">No spending data yet. Upload CSV and run checkup.</p> : null}
      {dist.length ? (
        <div className="chart-wrap">
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie dataKey="amount" nameKey="category" data={dist} outerRadius={95} label={(entry) => formatCompactINR(entry.amount)}>
                {dist.map((entry, idx) => (
                  <Cell key={entry.category} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip formatter={(value) => [formatINR(value), "Amount"]} />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </div>
      ) : null}

      <h3>Savings vs Expenses Trend</h3>
      {!savingsTrend.length ? <p className="small-text">No trend data yet. Add transactions first.</p> : null}
      {savingsTrend.length ? (
        <div className="chart-wrap">
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={savingsTrend}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="month" />
              <YAxis />
              <Tooltip formatter={(value) => formatINR(value)} />
              <Legend />
              <Bar dataKey="savings" fill="#0e7c66" radius={[4, 4, 0, 0]} minPointSize={8} />
              <Bar dataKey="expenses" fill="#d97f52" radius={[4, 4, 0, 0]} minPointSize={8} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      ) : null}

      <div className="row-inline">
        <h3>Score Trend Over Time</h3>
        <label className="toggle-inline">
          <input type="checkbox" checked={lastFiveOnly} onChange={(e) => setLastFiveOnly(e.target.checked)} />
          Last 5 reports only
        </label>
      </div>

      {scoreTrend.length ? (
        <div className="chart-wrap">
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={scoreTrend}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="ts" />
              <YAxis domain={[0, 100]} />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="score" stroke="#146a55" strokeWidth={3} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <p className="small-text">No score history yet.</p>
      )}

      <h3>Category-Wise Spending (Month Drill-down)</h3>
      {safeAnalytics.category_monthly_table?.length ? (
        <div className="table-wrap">
          <table className="analytics-table">
            <thead>
              <tr>
                <th>Month</th>
                <th>Category</th>
                <th>Amount</th>
                <th>Share</th>
              </tr>
            </thead>
            <tbody>
              {safeAnalytics.category_monthly_table.map((row, idx) => (
                <tr key={`${row.month}-${row.category}-${idx}`}>
                  <td>{row.month}</td>
                  <td>{row.category}</td>
                  <td>{formatINR(row.amount)}</td>
                  <td>{(row.share * 100).toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="small-text">No category drill-down data yet.</p>
      )}
    </section>
  );
}
