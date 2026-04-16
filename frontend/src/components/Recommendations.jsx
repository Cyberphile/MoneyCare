import React from "react";

const PRIORITY_ORDER = { high: 0, medium: 1, low: 2 };

export function Recommendations({ items }) {
  if (!items?.length) return null;

  const sorted = [...items].sort(
    (a, b) => (PRIORITY_ORDER[a.priority] ?? 99) - (PRIORITY_ORDER[b.priority] ?? 99)
  );

  return (
    <section className="card">
      <h2>Actionable Recommendations</h2>
      <div className="stack">
        {sorted.map((item, idx) => (
          <article className="rec" key={idx}>
            <div className="rec-header">
              <h3>{item.title}</h3>
              <span className={`pill pill-${item.priority}`}>{item.priority}</span>
            </div>
            <p>{item.impact}</p>
            <ul>
              {item.action_steps.map((step, i) => (
                <li key={i}>{step}</li>
              ))}
            </ul>
          </article>
        ))}
      </div>
    </section>
  );
}
