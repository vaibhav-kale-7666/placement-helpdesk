import os

import streamlit as st

st.set_page_config(page_title="AI Placement Helpdesk", page_icon="🎓")

try:  # Streamlit Cloud secrets
    if "GEMINI_API_KEY" in st.secrets:
        os.environ["GEMINI_API_KEY"] = st.secrets["GEMINI_API_KEY"]
except Exception:
    pass

import ingest  # noqa: E402
from agent import ask  # noqa: E402  (also loads .env for local runs)


@st.cache_resource
def ensure_db():
    """Build the vector DB on first start (needed on Streamlit Cloud)."""
    if not os.path.exists("chroma_db"):
        ingest.main()
    return True


ensure_db()

st.title("🎓 AI Placement Helpdesk")
st.caption("Ask about selection process, preparation topics, rules, packages, or check your eligibility.")

if not os.environ.get("GEMINI_API_KEY"):
    st.error("GEMINI_API_KEY not found. Add it to the .env file (local) or Streamlit Secrets (cloud).")
    st.stop()

EXAMPLES = [
    "What is the selection process of TCS?",
    "What should I prepare for Movate?",
    "My CGPA is 7.2 with 0 backlogs. Am I eligible for Infosys?",
    "Which companies allow 1 backlog?",
    "What documents should I carry for a drive?",
]

if "chat" not in st.session_state:
    st.session_state.chat = []

with st.sidebar:
    st.header("Try asking")
    for ex in EXAMPLES:
        if st.button(ex):
            st.session_state.pending = ex
    if st.button("🗑️ Clear chat"):
        st.session_state.chat = []

for m in st.session_state.chat:
    with st.chat_message(m["role"]):
        st.write(m["text"])
        if m.get("tools"):
            st.caption("🔧 Tools used: " + ", ".join(m["tools"]))

question = st.chat_input("Ask a placement question...") or st.session_state.pop("pending", None)
if question:
    st.chat_message("user").write(question)
    try:
        with st.spinner("Thinking..."):
            answer, tools = ask(question, history=st.session_state.chat)
    except Exception as e:
        st.error(f"Could not get an answer: {e}")
        st.stop()
    with st.chat_message("assistant"):
        st.write(answer)
        if tools:
            st.caption("🔧 Tools used: " + ", ".join(tools))
    st.session_state.chat.append({"role": "user", "text": question})
    st.session_state.chat.append({"role": "assistant", "text": answer, "tools": tools})
