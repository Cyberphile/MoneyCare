import React from "react";
import { formatINR } from "../utils/formatters";

export function GoalStrategyRecommendations({ items }) {
  if (!items?.length) return null;

  return (
    <section className="card">
      <h2>Goal-Based Schemes and Investment Strategies</h2>
      <div className="stack">
        {items.map((item, idx) => (
          <article className="rec" key={`${item.goal_title}-${idx}`}>
            <div className="rec-header">
              <div>
                <h3>{item.goal_title}</h3>
                <p className="small-text">{item.recommended_option}</p>
              </div>
              <span className={`pill pill-${item.suitability === "high" ? "low" : "medium"}`}>
                {item.option_type?.replaceAll("_", " ") || "strategy"}
              </span>
            </div>
            <p>{item.why_recommended}</p>
            <p className="small-text">
              <strong>Monthly contribution:</strong> {formatINR(item.monthly_contribution || 0)} |{" "}
              <strong>Remaining:</strong> {formatINR(item.remaining_amount || 0)} |{" "}
              <strong>Timeline:</strong>{" "}
              {item.estimated_months === null || item.estimated_months === undefined
                ? "Depends on future surplus"
                : `${item.estimated_months} month(s)`}
            </p>
            <ul>
              {(item.strategy_notes || []).map((note, noteIdx) => (
                <li key={noteIdx}>{note}</li>
              ))}
            </ul>
          </article>
        ))}
      </div>
    </section>
  );
}
