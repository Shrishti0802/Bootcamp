"use client";

import { useState } from "react";
import type { Citation } from "@/lib/types";

export function Chips({ citations }: { citations: Citation[] }) {
  return (
    <div className="mt-2 flex flex-wrap gap-2">
      {citations.map((c) => (
        <a
          key={`${c.file}-${c.page}`}
          href={`/docs/${encodeURIComponent(c.file)}#page=${c.page}`}
          target="_blank"
          rel="noreferrer"
          className="rounded-full border px-3 py-1 text-sm hover:underline"
        >
          {c.file}, p.{c.page}
        </a>
      ))}
    </div>
  );
}

export function Feedback({ answerId }: { answerId: string }) {
  const [note, setNote] = useState("");

  async function send(rating: "up" | "down") {
    try {
      const res = await fetch("/api/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answerId, rating }),
      });
      setNote(res.ok ? "Thanks!" : "Not saved, try again");
    } catch {
      setNote("Not saved, try again");
    }
  }

  return (
    <div className="mt-2 flex gap-3">
      <button onClick={() => send("up")} disabled={note === "Thanks!"} aria-label="Good answer">👍</button>
      <button onClick={() => send("down")} disabled={note === "Thanks!"} aria-label="Bad answer">👎</button>
      <span className="text-sm">{note}</span>
    </div>
  );
}