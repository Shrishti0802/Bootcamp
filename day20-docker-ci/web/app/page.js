"use client";

import { useEffect, useRef, useState } from "react";

const EXAMPLES = [
  "What is the wash capacity of the WF-T1477TP?",
  "How do I clean the lint filter?",
  "Who proposed the incremental model of policy formulation?",
];

const short = (name) => (name.length > 26 ? name.slice(0, 23) + "..." : name);

// turns [S1] markers into small numbered marks that match the source chips
function renderText(text, sources) {
  return text.split(/(\[S\d+\])/g).map((part, i) => {
    const m = part.match(/^\[S(\d+)\]$/);
    if (!m) return <span key={i}>{part}</span>;
    const src = sources.find((s) => s.id === Number(m[1]));
    return (
      <sup key={i} className="mark" title={src ? `${src.file}, page ${src.page}` : ""}>
        {m[1]}
      </sup>
    );
  });
}

export default function Page() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const abortRef = useRef(null);
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  function patchLast(patch) {
    setMessages((prev) =>
      prev.map((m, i) =>
        i === prev.length - 1 ? { ...m, ...(typeof patch === "function" ? patch(m) : patch) } : m
      )
    );
  }

  function handle(ev) {
    if (ev.type === "start") patchLast({ requestId: ev.request_id, phase: "streaming" });
    else if (ev.type === "sources") patchLast({ sources: ev.sources });
    else if (ev.type === "notice") patchLast({ notice: ev.message });
    else if (ev.type === "token") patchLast((m) => ({ text: m.text + ev.text, phase: "streaming" }));
    else if (ev.type === "done") patchLast({ phase: "done", status: ev.status, cited: ev.cited || [] });
    else if (ev.type === "error") patchLast({ error: ev.message });
  }

  async function send(question) {
    const q = question.trim();
    if (busy || q.length < 3) return;
    setMessages((prev) => [
      ...prev,
      { role: "user", text: q },
      { role: "bot", text: "", sources: [], cited: [], phase: "waiting", notice: "", error: "", requestId: "", rating: "", ratingState: "" },
    ]);
    setInput("");
    setBusy(true);
    const controller = new AbortController();
    abortRef.current = controller;
    try {
      const res = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: q }),
        signal: controller.signal,
      });
      if (!res.ok || !res.body) {
        let msg = "Something went wrong. Please try again.";
        try {
          msg = (await res.json()).error || msg;
        } catch {}
        patchLast({ phase: "error", error: msg });
        return;
      }
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        let idx;
        while ((idx = buffer.indexOf("\n")) >= 0) {
          const line = buffer.slice(0, idx).trim();
          buffer = buffer.slice(idx + 1);
          if (line) handle(JSON.parse(line));
        }
      }
      patchLast((m) => (m.phase === "streaming" || m.phase === "waiting" ? { phase: "done" } : {}));
    } catch (err) {
      if (err.name === "AbortError") patchLast({ phase: "stopped" });
      else patchLast({ phase: "error", error: "The connection was lost. Check that the backend is running." });
    } finally {
      setBusy(false);
      abortRef.current = null;
    }
  }

  async function rate(index, rating) {
    const m = messages[index];
    if (!m || !m.requestId || m.ratingState === "saving" || m.ratingState === "saved") return;
    const set = (patch) => setMessages((prev) => prev.map((x, i) => (i === index ? { ...x, ...patch } : x)));
    set({ rating, ratingState: "saving" });
    try {
      const res = await fetch("/api/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ request_id: m.requestId, rating }),
      });
      if (!res.ok) throw new Error("save failed");
      set({ ratingState: "saved" });
    } catch {
      set({ rating: "", ratingState: "failed" });
    }
  }

  return (
    <main className="app">
      <header className="top">
        <h1>Manuals Chat</h1>
        <p>Ask about the equipment manuals and policy documents. Every answer links to its source page.</p>
      </header>

      <section className="chat" aria-live="polite">
        {messages.length === 0 && (
          <div className="empty">
            <strong>Ask a question to get started</strong>
            <div className="examples">
              {EXAMPLES.map((e) => (
                <button key={e} type="button" className="example" onClick={() => send(e)}>
                  {e}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) =>
          m.role === "user" ? (
            <div className="row user" key={i}>
              <div className="bubble user">{m.text}</div>
            </div>
          ) : (
            <div className="row" key={i}>
              <div className="bubble bot">
                {m.phase === "waiting" && (
                  <span className="typing">
                    Searching the manuals<span>.</span><span>.</span><span>.</span>
                  </span>
                )}
                {m.text && <span>{renderText(m.text, m.sources)}</span>}
                {m.phase === "streaming" && <span className="cursor" />}
                {m.notice && <div className="notice">{m.notice}</div>}
                {m.phase === "stopped" && <div className="notice">Stopped.</div>}
                {m.error && <div className="error">{m.error}</div>}

                {m.sources.length > 0 && (
                  <div className="sources">
                    <span className="label">Sources</span>
                    {m.sources.map((s) => (
                      <a
                        key={s.id}
                        className={"chip" + (m.cited.includes(s.id) ? " cited" : "")}
                        href={s.url}
                        target="_blank"
                        rel="noreferrer"
                        title={s.snippet}
                      >
                        [{s.id}] {short(s.file)} p.{s.page}
                      </a>
                    ))}
                  </div>
                )}

                {m.phase === "done" && m.requestId && (
                  <div className="feedback">
                    {m.ratingState === "saving" || m.ratingState === "saved" ? (
                      <span className="thanks">
                        {m.ratingState === "saving"
                          ? "Saving..."
                          : `Thanks for your feedback (${m.rating === "up" ? "helpful" : "not helpful"})`}
                      </span>
                    ) : (
                      <>
                        <span className="label">Was this helpful?</span>
                        <button type="button" className="thumb" aria-label="Helpful" onClick={() => rate(i, "up")}>
                          👍
                        </button>
                        <button type="button" className="thumb" aria-label="Not helpful" onClick={() => rate(i, "down")}>
                          👎
                        </button>
                        {m.ratingState === "failed" && (
                          <span className="error inline">Could not save feedback. Try again.</span>
                        )}
                      </>
                    )}
                  </div>
                )}
              </div>
            </div>
          )
        )}
        <div ref={endRef} />
      </section>

      <form
        className="composer"
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question about the manuals..."
          maxLength={500}
          autoFocus
        />
        {busy ? (
          <button type="button" className="stop" onClick={() => abortRef.current?.abort()}>
            Stop
          </button>
        ) : (
          <button type="submit" disabled={input.trim().length < 3}>
            Send
          </button>
        )}
      </form>
    </main>
  );
}