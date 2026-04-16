import React from "react";
import { ChatAssistant } from "../components/ChatAssistant";

export function AssistantPage({ messages, onAsk, loading, chatStatus, checkup }) {
  return (
    <>
      <section className="card">
        <h2>Advisor Context</h2>
        {checkup?.report ? (
          <div className="small-text">
            <p><strong>Latest score:</strong> {checkup.report.score} ({checkup.report.risk_level})</p>
            <p><strong>Top issue:</strong> {checkup.report.key_issues?.[0] || "No issue detected"}</p>
            <p><strong>Top recommendation:</strong> {checkup.report.recommendations?.[0]?.title || "No recommendation yet"}</p>
          </div>
        ) : (
          <p className="small-text">Run a checkup first so the assistant can use your current financial context.</p>
        )}
      </section>
      <ChatAssistant messages={messages} onAsk={onAsk} loading={loading} chatStatus={chatStatus} />
    </>
  );
}
