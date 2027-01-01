export const dynamic = "force-dynamic";

export async function POST(request) {
  let body;
  try {
    body = await request.json();
  } catch {
    return Response.json({ error: "Invalid request." }, { status: 400 });
  }
  try {
    const res = await fetch(`${process.env.API_URL}/feedback`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-API-Key": process.env.API_KEY || "" },
      body: JSON.stringify({ request_id: body.request_id, rating: body.rating }),
      cache: "no-store",
    });
    if (!res.ok) return Response.json({ error: "Could not save feedback." }, { status: 502 });
    return Response.json({ ok: true });
  } catch {
    return Response.json({ error: "Cannot reach the answer service." }, { status: 502 });
  }
}