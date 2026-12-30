import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
model = os.getenv("MODEL")
c = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=os.getenv("OPENROUTER_API_KEY"), max_retries=0)
try:
    r = c.chat.completions.create(model=model, messages=[{"role": "user", "content": "Reply with the single word: ready"}])
    print(model, "->", (r.choices[0].message.content or "").strip()[:60])
except Exception as e:
    print(type(e).__name__, ":", str(e)[:300])