export const dynamic = "force-dynamic";

// The browser calls this route. It adds the API key on the server and passes the stream through.
export async function POST(request) {
  let body;
  try {
    body = await request.json();
  } catch {
    return Response.json({ error: "Invalid request." }, { status: 400 });
  }
  let upstream;
  try {
    upstream = await fetch(`${process.env.API_URL}/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-API-Key": process.env.API_KEY || "" },
      body: JSON.stringify({ question: body.question }),
      signal: request.signal,
      cache: "no-store",
    });
  } catch {
    return Response.json(
      { error: "Cannot reach the answer service. Is the backend running on port 8000?" },
      { status: 502 }
    );
  }
  if (!upstream.ok || !upstream.body) {
    const message =
      upstream.status === 422
        ? "Please type a question of 3 to 500 characters."
        : upstream.status === 401
        ? "The frontend and backend API keys do not match."
        : `The answer service returned an error (${upstream.status}).`;
    return Response.json({ error: message }, { status: 502 });
  }
  return new Response(upstream.body, {
    headers: {
      "Content-Type": "application/x-ndjson; charset=utf-8",
      "Cache-Control": "no-store, no-transform",
      "X-Accel-Buffering": "no",
    },
  });
}