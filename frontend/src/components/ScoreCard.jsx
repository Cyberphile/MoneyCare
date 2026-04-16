import React from "react";

export function ScoreCard({ checkup }) {
  if (!checkup?.report) return null;
  const report = checkup.report;

  return (
    <section className="card">
      <h2>Financial Health Score</h2>
      <div className="score-row">
        <div className="score-circle">{report.score}</div>
        <div>
          <p><strong>Risk Level:</strong> {report.risk_level.toUpperCase()}</p>
          <p><strong>Savings Rate:</strong> {(report.monthly_snapshot.savings_rate * 100).toFixed(1)}%</p>
          <p><strong>Rule-based Score:</strong> {checkup.rule_based_score ?? "N/A"}</p>
          <p><strong>ML Predicted Score:</strong> {checkup.ml_insights?.score ?? "N/A"}</p>
        </div>
      </div>

      <h3>Scoring Breakdown (Transparent Weights)</h3>
      {Object.keys(checkup.score_breakdown?.weighted_points || {}).length ? (
        <ul>
          {Object.entries(checkup.score_breakdown?.weighted_points || {}).map(([key, value]) => (
            <li key={key}>{key.replaceAll("_", " ")}: {value} / {checkup.score_breakdown?.weights?.[key]}</li>
          ))}
        </ul>
      ) : (
        <p className="small-text">Run a fresh checkup to view detailed breakdown.</p>
      )}

      <h3>Explainable AI</h3>
      <p>{checkup.explainability?.summary || "Run a fresh checkup to view explainability summary."}</p>

      <h3>Key Issues</h3>
      <ul>
        {report.key_issues.map((issue, idx) => (
          <li key={idx}>{issue}</li>
        ))}
      </ul>
    </section>
  );
}
