import os
import time

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
model = os.getenv("LLM_MODEL") or os.getenv("MODEL")
c = OpenAI(base_url=os.getenv("LLM_BASE_URL", "https://openrouter.ai/api/v1"),
           api_key=os.getenv("LLM_API_KEY") or os.getenv("OPENROUTER_API_KEY") or "missing", max_retries=0)
t0 = time.perf_counter()
try:
    r = c.chat.completions.create(model=model, max_tokens=300,
                                  messages=[{"role": "user", "content": "Reply with the single word: ready"}])
    print(model, "->", (r.choices[0].message.content or "").strip()[:60], f"({(time.perf_counter() - t0) * 1000:.0f} ms)")
except Exception as e:
    print(type(e).__name__, ":", str(e)[:300])