import React from "react";

export function HistoryChart({ reports }) {
  if (!reports?.length) return null;
  const points = [...reports].reverse();

  return (
    <section className="card">
      <h2>Progress Tracking</h2>
      <div className="trend-wrap">
        {points.map((r) => (
          <div className="trend-col" key={r.id} title={`${r.created_at}: ${r.report.score}`}>
            <div className="trend-bar" style={{ height: `${Math.max(5, r.report.score)}%` }} />
            <span>{r.report.score}</span>
          </div>
        ))}
      </div>
    </section>
  );
}
