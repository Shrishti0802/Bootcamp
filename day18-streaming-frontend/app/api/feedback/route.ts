import { appendFile, mkdir } from "fs/promises";
import path from "path";

export async function POST(req: Request) {
  const body = await req.json().catch(() => null);
  const { answerId, rating } = body ?? {};
  if (typeof answerId !== "string" || !["up", "down"].includes(rating)) {
    return Response.json({ error: "Invalid feedback" }, { status: 400 });
  }
  const dir = path.join(process.cwd(), "data");
  await mkdir(dir, { recursive: true });
  const record = { answerId, rating, at: new Date().toISOString() };
  await appendFile(path.join(dir, "feedback.jsonl"), JSON.stringify(record) + "\n");
  return Response.json({ ok: true });
}