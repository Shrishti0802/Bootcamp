import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
model = os.getenv("LLM_MODEL") or os.getenv("MODEL")
c = OpenAI(base_url=os.getenv("LLM_BASE_URL", "https://openrouter.ai/api/v1"),
           api_key=os.getenv("LLM_API_KEY") or os.getenv("OPENROUTER_API_KEY"))
r = c.chat.completions.create(model=model, max_tokens=200,
                              messages=[{"role": "user", "content": "Reply with the single word: ready"}])
print(model, "->", r.choices[0].message.content)