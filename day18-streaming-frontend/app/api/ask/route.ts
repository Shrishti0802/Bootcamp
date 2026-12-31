import type { Citation, StreamEvent } from "@/lib/types";

function stream(answer: string, sources: Citation[]) {
  const encoder = new TextEncoder();
  const body = new ReadableStream({
    async start(controller) {
      const send = (e: StreamEvent) =>
        controller.enqueue(encoder.encode(JSON.stringify(e) + "\n"));
      for (const word of answer.split(/(?<=\s)/)) {
        send({ type: "token", text: word });
        await new Promise((r) => setTimeout(r, 40));
      }
      for (const s of sources) send({ type: "citation", file: s.file, page: s.page });
      send({ type: "done" });
      controller.close();
    },
  });
  return new Response(body, { headers: { "Content-Type": "application/x-ndjson" } });
}

export async function POST(req: Request) {
  const input = await req.json().catch(() => null);
  const question = typeof input?.question === "string" ? input.question.trim() : "";
  if (question.length < 3 || question.length > 500) {
    return new Response("Question must be 3 to 500 characters", { status: 400 });
  }

  const backend = process.env.BACKEND_URL;
  if (!backend) {
    if (question === "fail") return new Response("Mock failure", { status: 500 });
    await new Promise((r) => setTimeout(r, 800));
    return stream(`Mock answer to: ${question}`, [{ file: "manual.pdf", page: 3 }]);
  }

  try {
    const res = await fetch(`${backend}/ask`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-API-Key": process.env.BACKEND_API_KEY ?? "",
      },
      body: JSON.stringify({ question }),
    });
    if (!res.ok) return new Response(`Backend error ${res.status}`, { status: 502 });
    const data: { answer: string; sources: Citation[] } = await res.json();
    return stream(data.answer, data.sources);
  } catch {
    return new Response("Cannot reach the backend", { status: 502 });
  }
}