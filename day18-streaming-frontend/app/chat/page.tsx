"use client";

import { useState } from "react";
import type { Message, StreamEvent } from "@/lib/types";
import { Chips, Feedback } from "./Extras";

export default function ChatPage() {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const busy = messages.some((m) => m.status === "loading" || m.status === "streaming");

  const update = (id: string, change: (m: Message) => Message) =>
    setMessages((all) => all.map((m) => (m.id === id ? change(m) : m)));

  async function ask(e: React.SyntheticEvent) {
    e.preventDefault();
    const question = input.trim();
    if (!question || busy) return;

    const id = crypto.randomUUID();
    setMessages((all) => [...all, { id, question, answer: "", citations: [], status: "loading" }]);
    setInput("");

    const handle = (line: string) => {
      if (!line) return;
      const event: StreamEvent = JSON.parse(line);
      if (event.type === "token") {
        update(id, (m) => ({ ...m, status: "streaming", answer: m.answer + event.text }));
      } else if (event.type === "citation") {
        update(id, (m) => ({ ...m, citations: [...m.citations, event] }));
      } else {
        update(id, (m) => ({ ...m, status: "done" }));
      }
    };

    try {
      const res = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      if (!res.ok || !res.body) throw new Error(await res.text());

      const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer = "";
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += value;
        const lines = buffer.split("\n");
        buffer = lines.pop() ?? "";
        lines.forEach(handle);
      }
    } catch (err) {
      const error = err instanceof Error ? err.message : "Something went wrong";
      update(id, (m) => ({ ...m, status: "error", error }));
    }
  }

  return (
    <main className="mx-auto max-w-2xl p-4">
      <h1 className="mb-4 text-2xl font-bold">Manual Assistant</h1>
      {messages.map((m) => (
        <section key={m.id} className="mb-6">
          <p className="font-semibold">{m.question}</p>
          {m.status === "loading" && <p className="animate-pulse">Searching the manuals…</p>}
          <p className="whitespace-pre-wrap">{m.answer}</p>
          {m.status === "error" && <p className="text-red-500">Error: {m.error}</p>}
          <Chips citations={m.citations} />
          {m.status === "done" && <Feedback answerId={m.id} />}
        </section>
      ))}
      <form onSubmit={ask} className="flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          minLength={3}
          maxLength={500}
          placeholder="Ask about a manual"
          aria-label="Question"
          className="flex-1 rounded border p-2"
        />
        <button disabled={busy} className="rounded border px-4 disabled:opacity-50">
          {busy ? "Answering…" : "Ask"}
        </button>
      </form>
    </main>
  );
}