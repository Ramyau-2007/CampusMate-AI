"""TECHNOPIA 2.0 campus helpdesk — Streamlit user interface."""

import streamlit as st

from ai_engine import CampusAssistant, MissingAPIKeyError
from knowledge_base import KNOWLEDGE_BASE, KNOWLEDGE_STATUS

st.set_page_config(
    page_title="CampusMate | TECHNOPIA 2.0",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """<style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
    :root { --ink:#28342e; --muted:#69766e; --coral:#d97962; --sage:#728b72; --paper:#fbf8f1; }
    .stApp { background: radial-gradient(ellipse at 12% 0%, #f6e9dc 0, transparent 34%), var(--paper); color:var(--ink); font-family:'DM Sans',sans-serif; }
    [data-testid="stHeader"] { background:transparent; }
    .block-container { max-width: 1000px; padding-top: 1.7rem; padding-bottom: 4rem; }
    h1,h2,h3 { font-family:'Manrope',sans-serif !important; color:var(--ink) !important; }
    .brand { display:flex; align-items:center; gap:12px; font-weight:700; letter-spacing:.02em; color:var(--ink); }
    .brand-mark { width:42px; height:42px; display:grid; place-items:center; border-radius:14px; background:#e7eee4; font-size:22px; }
    .eyebrow { text-transform:uppercase; letter-spacing:.16em; color:var(--sage); font-weight:700; font-size:.72rem; margin:2rem 0 .6rem; }
    .hero { font:800 clamp(2.2rem,6vw,4.25rem)/1.06 'Manrope',sans-serif; letter-spacing:-.055em; max-width:780px; margin:0 0 1rem; }
    .hero em { color:var(--coral); font-style:normal; }
    .subhead { color:var(--muted); max-width:650px; font-size:1.06rem; line-height:1.7; }
    .status { border:1px solid #eadfd2; background:#fffaf2; color:#796b57; padding:11px 15px; border-radius:12px; font-size:.88rem; }
    .section-label { color:var(--muted); font-size:.87rem; font-weight:700; margin:1.6rem 0 .7rem; }
    .stButton button { border-radius:12px; border:1px solid #e8dfd2; color:var(--ink); background:#fffdf9; min-height:44px; transition:all .15s ease; }
    .stButton button:hover { border-color:var(--coral); color:#a64f3e; background:#fff8f3; }
    [data-testid="stChatMessage"] { border:1px solid #eee5d9; border-radius:16px; background:#fffdf9; padding:1rem; }
    [data-testid="stChatInput"] textarea { background:#fffdf9; border-radius:15px; }
    .stChatInput button { color:var(--coral) !important; }
    hr { border-color:#e9e1d6; }
    footer { visibility:hidden; }
    </style>""",
    unsafe_allow_html=True,
)

with st.container():
    st.markdown('<div class="brand"><div class="brand-mark">🌿</div><div>CampusMate <span style="font-weight:400;color:#879087">· TECHNOPIA 2.0</span></div></div>', unsafe_allow_html=True)
    st.markdown('<div class="eyebrow">Your campus, a little easier</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero">Good answers for <em>campus life.</em></div>', unsafe_allow_html=True)
    st.markdown('<div class="subhead">Ask about academics, exams, placements, hostel, library, administration, or events. CampusMate uses the university information provided to it and will say when a detail is not available.</div>', unsafe_allow_html=True)

if KNOWLEDGE_STATUS != "ready":
    st.markdown(
        '<div class="status">Campus information has not been added yet. Answers that depend on university-specific facts will be marked unavailable until the official details are added to <code>campus_information.md</code>.</div>',
        unsafe_allow_html=True,
    )

if "messages" not in st.session_state:
    st.session_state.messages = []

categories = {
    "📚 Academics": "What academic support services are available?",
    "📝 Examinations": "Where can I find examination timetable information?",
    "💼 Placements": "What placement training information is available?",
    "🏠 Hostel": "How do I report a hostel maintenance complaint?",
    "📖 Library": "What library services and timings are listed?",
    "🎉 Events": "What university events are coming up?",
}

st.markdown('<div class="section-label">Explore a topic</div>', unsafe_allow_html=True)
cols = st.columns(6)
for col, (label, question) in zip(cols, categories.items()):
    with col:
        if st.button(label, key=f"topic_{label}", use_container_width=True):
            st.session_state.pending_prompt = question

left, right = st.columns([1, 5])
with left:
    if st.button("↺ Clear chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

if not st.session_state.messages:
    st.markdown('<div class="section-label">A few things you can ask</div>', unsafe_allow_html=True)
    suggestions = [
        "How can I get academic help?",
        "Is an upcoming exam date listed?",
        "What placement preparation is available?",
        "How do I report a hostel issue?",
    ]
    suggestion_cols = st.columns(4)
    for col, question in zip(suggestion_cols, suggestions):
        with col:
            if st.button(question, key=f"suggest_{question}", use_container_width=True):
                st.session_state.pending_prompt = question

for message in st.session_state.messages:
    with st.chat_message(message["role"], avatar="🌿" if message["role"] == "assistant" else "🙂"):
        st.markdown(message["content"])

prompt = st.chat_input("Ask anything about campus life…")
if not prompt:
    prompt = st.session_state.pop("pending_prompt", None)

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="🙂"):
        st.markdown(prompt)
    with st.chat_message("assistant", avatar="🌿"):
        try:
            with st.spinner("Checking the campus information…"):
                assistant = CampusAssistant(KNOWLEDGE_BASE)
                answer = assistant.answer(prompt, st.session_state.messages[:-1])
            st.markdown(answer)
        except MissingAPIKeyError:
            answer = "CampusMate is not connected yet. Add your Groq API key to the local `.env` file as `GROQ_API_KEY=...`, then restart the app."
            st.info(answer)
        except Exception as exc:
            answer = "I couldn't reach the helpdesk service just now. Please check your connection and try again. If this continues, check the Groq API key and service status."
            st.error(answer)
            # Keep details in the local terminal rather than exposing them to students.
            print(f"CampusMate request failed: {type(exc).__name__}: {exc}")
    st.session_state.messages.append({"role": "assistant", "content": answer})

st.markdown("<div style='text-align:center;color:#899188;font-size:.78rem;margin-top:3rem'>CampusMate · TECHNOPIA 2.0 · Answers grounded in supplied university information</div>", unsafe_allow_html=True)
