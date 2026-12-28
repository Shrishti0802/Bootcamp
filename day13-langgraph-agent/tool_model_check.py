import os

from dotenv import load_dotenv

load_dotenv()
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI


@tool
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b


model = os.getenv("AGENT_MODEL") or os.getenv("MODEL")
llm = ChatOpenAI(model=model, base_url="https://openrouter.ai/api/v1",
                 api_key=os.getenv("OPENROUTER_API_KEY"), temperature=0).bind_tools([add])
r = llm.invoke("What is 17 plus 25? Use the tool.")
print(model, "->", r.tool_calls if r.tool_calls else "NO TOOL CALL: this model cannot do tool calling")