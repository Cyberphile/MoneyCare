import React, { useState } from "react";

export function ChatAssistant({ messages, onAsk, loading, chatStatus }) {
  const [input, setInput] = useState("");

  async function submit(e) {
    e.preventDefault();
    const text = input.trim();
    if (!text || loading) return;
    await onAsk(text);
    setInput("");
  }

  return (
    <section className="card">
      <h2>AI Financial Assistant</h2>
      <p className="small-text">Ask practical money questions based on your current profile and checkup.</p>
      <div className={`assistant-mode ${chatStatus?.llm_available ? "assistant-mode-llm" : "assistant-mode-fallback"}`}>
        {chatStatus?.llm_available
          ? "Advisor mode: LLM enabled. Answers use full AI response generation with your saved context."
          : "Advisor mode: fallback. Responses use your saved context, but without live LLM reasoning until OPENAI_API_KEY is configured."}
      </div>
      {chatStatus?.response_mode === "fallback" && chatStatus?.llm_available ? (
        <div className="assistant-mode assistant-mode-fallback">
          Last response used fallback due to an API/runtime issue. The assistant is still LLM-enabled overall.
        </div>
      ) : null}

      <div className="chat-box">
        {(messages || []).length ? (
          messages.map((m, idx) => (
            <div key={`${m.created_at}-${idx}`} className={`chat-msg chat-${m.role}`}>
              <strong>{m.role === "assistant" ? "Assistant" : "You"}:</strong> {m.message}
            </div>
          ))
        ) : (
          <p className="small-text">No messages yet. Ask your first question.</p>
        )}
      </div>

      <form onSubmit={submit} className="chat-form">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="e.g., In how many months can I improve my score if I cut shopping by 20%?"
          maxLength={1200}
        />
        <button type="submit" disabled={loading}>{loading ? "Thinking..." : "Ask"}</button>
      </form>
    </section>
  );
}
