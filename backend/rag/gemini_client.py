"""
rag/gemini_client.py
-----------------------
The only file in this project that calls Gemini. Kept isolated so
if you ever swap LLM providers, this is the single file to change.

Uses the new unified `google-genai` SDK (package: google-genai,
import: `from google import genai`). The older `google-generativeai`
package is deprecated/legacy — avoid it in new code.
"""

from google import genai
from backend.config import settings

_client = genai.Client(api_key=settings.GOOGLE_API_KEY)

# gemini-2.0-flash is fast and inexpensive — a good default for an
# internal tool like this. Swap to a "pro" variant if you need higher
# quality reasoning and don't mind higher latency/cost.
MODEL_NAME = "gemini-3.1-flash-lite"


def generate_answer(prompt: str) -> str:
    """
    Sends the assembled prompt to Gemini and returns the plain text answer.
    """
    response = _client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
    )
    # response.text may be None; ensure we always return a string
    return response.text or ""