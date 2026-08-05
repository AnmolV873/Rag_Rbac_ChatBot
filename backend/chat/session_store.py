"""
chat/session_store.py
------------------------
Server-side conversation memory, keyed by username (from the JWT).

IMPORTANT LIMITATIONS (be aware of these):
- This is an in-memory Python dict. It resets to empty every time
  the server restarts (uvicorn --reload included).
- It only works correctly with a SINGLE server process. If you ever
  run multiple uvicorn workers or deploy multiple instances behind
  a load balancer, each process would have its own separate memory,
  and a user's follow-up question could hit a different process
  with no history. Fine for development / a single-instance internal
  tool; would need to move to Redis or a DB table for real production
  multi-instance deployment.
- History is shared across all of a user's open tabs/sessions, since
  it's keyed only by username, not by browser session. Acceptable for
  an internal tool; a "New chat" button (clear_history) is provided
  if you want to let users explicitly reset it.
"""

from dataclasses import dataclass, field

MAX_TURNS = 6  # how many past (question, answer) pairs to remember per user


@dataclass
class Turn:
    question: str
    answer: str


# The actual in-memory store: { username: [Turn, Turn, ...] }
_sessions: dict[str, list[Turn]] = {}


def get_history(user_name: str) -> list[Turn]:
    """Returns this user's conversation history (empty list if none yet)."""
    return _sessions.get(user_name, [])


def add_turn(user_name: str, question: str, answer: str) -> None:
    """
    Appends a new (question, answer) pair to this user's history.
    Trims to the most recent MAX_TURNS so the history sent to Gemini
    doesn't grow unbounded (which would slow requests and cost more).
    """
    history = _sessions.setdefault(user_name, [])
    history.append(Turn(question=question, answer=answer))

    if len(history) > MAX_TURNS:
        _sessions[user_name] = history[-MAX_TURNS:]


def clear_history(user_name: str) -> None:
    """Wipes this user's history. Useful for a 'New chat' button in Streamlit."""
    _sessions.pop(user_name, None)