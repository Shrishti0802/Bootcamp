from dotenv import load_dotenv

load_dotenv()
from langfuse import get_client

ok = get_client().auth_check()
print("Langfuse connected" if ok else "Langfuse FAILED: check the 3 LANGFUSE lines in .env")