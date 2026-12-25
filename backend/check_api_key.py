"""Checks GOOGLE_API_KEY with one tiny request. Never prints the key or raw errors."""
from dotenv import load_dotenv
import os

load_dotenv()

if not os.getenv("GOOGLE_API_KEY"):
    raise SystemExit("MISSING: GOOGLE_API_KEY is not set in backend\\.env")

try:
    from llm.gemini import llm
    reply = llm.invoke("Reply with OK")
    print("VALID. Token usage:", reply.usage_metadata)
except Exception as exc:
    message = str(exc)
    codes = [c for c in ("400", "401", "403", "404", "429", "500", "503") if c in message]
    print("FAILED:", type(exc).__name__, "HTTP code(s):", codes or "unknown")
