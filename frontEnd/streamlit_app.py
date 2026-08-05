"""
frontend/streamlit_app.py
----------------------------
Streamlit UI for the RBAC RAG chatbot. Talks to the FastAPI backend
over plain HTTP using the `requests` library — this file has NO
direct access to MySQL, Chroma, or Gemini. It only ever calls:

    POST /login      -> get a JWT
    POST /chat        -> ask a question (JWT sent as Bearer token)
    POST /chat/new    -> clear server-side conversation memory

Run this with:
    uv run streamlit run frontend/streamlit_app.py

Make sure the FastAPI server is already running (uvicorn) before
you use this, otherwise every request will fail with a connection error.
"""

import requests
import streamlit as st

API_BASE_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="Internal Company Chatbot", page_icon="💬", layout="centered")


# --------------------------------------------------------------------------
# Session state setup
# --------------------------------------------------------------------------
# Streamlit re-runs this whole script top-to-bottom on every interaction,
# so anything that needs to persist between reruns (login state, chat
# history for DISPLAY purposes) must live in st.session_state.
if "access_token" not in st.session_state:
    st.session_state.access_token = None
    st.session_state.user_name = None
    st.session_state.role = None
    st.session_state.messages = []  # only for displaying the conversation in the UI


def is_logged_in() -> bool:
    return st.session_state.access_token is not None


def auth_headers() -> dict:
    return {"Authorization": f"Bearer {st.session_state.access_token}"}


def logout():
    st.session_state.access_token = None
    st.session_state.user_name = None
    st.session_state.role = None
    st.session_state.messages = []


# --------------------------------------------------------------------------
# Login screen
# --------------------------------------------------------------------------
def render_login():
    st.title("💬 Internal Company Chatbot")
    st.subheader("Log in")

    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in")

    if submitted:
        if not username or not password:
            st.error("Please enter both username and password.")
            return

        try:
            # NOTE: /login expects form-urlencoded data (OAuth2PasswordRequestForm),
            # so we use `data=` here, NOT `json=`. This is a common mistake —
            # using json= here would silently fail login.
            response = requests.post(
                f"{API_BASE_URL}/login",
                data={"username": username, "password": password},
                timeout=10,
            )
        except requests.exceptions.ConnectionError:
            st.error(
                "Could not reach the backend server. "
                "Make sure it's running: `uv run uvicorn backend.main:app --reload`"
            )
            return

        if response.status_code == 200:
            data = response.json()
            st.session_state.access_token = data["access_token"]
            st.session_state.user_name = data["user_name"]
            st.session_state.role = data["role"]
            st.rerun()
        else:
            st.error("Incorrect username or password.")


# --------------------------------------------------------------------------
# Chat screen
# --------------------------------------------------------------------------
def render_chat():
    with st.sidebar:
        st.markdown(f"**Logged in as:** {st.session_state.user_name}")
        st.markdown(f"**Role:** {st.session_state.role}")

        if st.button("🆕 New chat"):
            try:
                requests.post(f"{API_BASE_URL}/chat/new", headers=auth_headers(), timeout=10)
            except requests.exceptions.ConnectionError:
                pass  # if the server's down, there's nothing to clear anyway
            st.session_state.messages = []
            st.rerun()

        if st.button("🚪 Log out"):
            logout()
            st.rerun()

    st.title("💬 Internal Company Chatbot")

    # Replay the conversation so far (purely visual — the backend
    # keeps its OWN memory server-side, keyed by username; this is
    # just what's shown on screen).
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("sources"):
                with st.expander("Sources"):
                    for src in msg["sources"]:
                        st.markdown(f"- **{src['source']}** ({src['department']})")

    user_input = st.chat_input("Ask something...")

    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    response = requests.post(
                        f"{API_BASE_URL}/chat",
                        json={"query": user_input},
                        headers=auth_headers(),
                        timeout=60,
                    )
                except requests.exceptions.ConnectionError:
                    st.error("Could not reach the backend server.")
                    return

                if response.status_code == 401:
                    st.error("Your session has expired. Please log in again.")
                    logout()
                    st.rerun()
                    return

                if response.status_code != 200:
                    st.error(f"Something went wrong: {response.text}")
                    return

                data = response.json()
                answer = data["answer"]
                sources = data["sources"]

                st.markdown(answer)
                if sources:
                    with st.expander("Sources"):
                        for src in sources:
                            st.markdown(f"- **{src['source']}** ({src['department']})")

        st.session_state.messages.append(
            {"role": "assistant", "content": answer, "sources": sources}
        )


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------
if is_logged_in():
    render_chat()
else:
    render_login()