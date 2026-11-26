"""TECHNOPIA 2.0 campus helpdesk — Streamlit user interface."""

from pathlib import Path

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
    :root { --ink:#20364a; --muted:#63788a; --blue:#4b8fbe; --blue-dark:#2f6f9f; --blue-soft:#e9f4fb; --line:#d9e7f0; --paper:#f4f9fc; --white:#ffffff; }
    .stApp { background:var(--paper); color:var(--ink); font-family:'DM Sans',sans-serif; }
    [data-testid="stHeader"] { background:transparent; }
    .block-container { max-width: 1120px; padding-top: 1.5rem; padding-bottom: 4rem; }
    h1,h2,h3 { font-family:'Manrope',sans-serif !important; color:var(--ink) !important; }
    .brand { display:flex; align-items:center; gap:12px; font-weight:700; letter-spacing:.02em; color:var(--ink); }
    .brand-mark { width:42px; height:42px; display:grid; place-items:center; border-radius:14px; background:var(--blue-soft); color:var(--blue-dark); font-size:21px; }
    .hero-wrap { margin:1.35rem 0 1.1rem; padding:clamp(1.4rem,4vw,2.7rem); border:1px solid var(--line); border-radius:26px; background:var(--white); box-shadow:0 12px 34px rgba(54,101,135,.07); }
    .eyebrow { display:inline-block; text-transform:uppercase; letter-spacing:.14em; color:var(--blue-dark); background:var(--blue-soft); font-weight:700; font-size:.7rem; padding:7px 10px; border-radius:20px; margin:0 0 1rem; }
    .hero { font:800 clamp(2.15rem,5.6vw,3.7rem)/1.07 'Manrope',sans-serif; letter-spacing:-.052em; max-width:640px; margin:0 0 .9rem; }
    .hero em { color:var(--blue); font-style:normal; }
    .subhead { color:var(--muted); max-width:590px; font-size:1rem; line-height:1.7; }
    .location-chip { display:inline-block; margin-top:1.1rem; padding:8px 11px; color:#48677e; background:#f3f8fb; border:1px solid var(--line); border-radius:10px; font-size:.83rem; }
    .hero-photo { width:100%; height:100%; min-height:260px; max-height:340px; object-fit:cover; border:1px solid var(--line); border-radius:19px; }
    [data-testid="stImage"] img { width:100%; max-height:350px; object-fit:cover; border:1px solid var(--line); border-radius:19px; }
    .photo-placeholder { min-height:260px; height:100%; display:flex; align-items:flex-end; padding:1.3rem; border:1px dashed #b9d2e3; border-radius:19px; color:#55758c; background:#edf6fb; }
    .photo-placeholder strong { display:block; color:#315e7d; font:700 1.15rem 'Manrope',sans-serif; margin-bottom:.35rem; }
    .status { border:1px solid #eadcae; background:#fffaf0; color:#705c25; padding:11px 15px; border-radius:12px; font-size:.88rem; }
    .section-label { color:#48677e; font-size:.87rem; font-weight:700; margin:1.45rem 0 .65rem; }
    .stButton button { border-radius:12px; border:1px solid var(--line); color:#29475d; background:var(--white); min-height:44px; transition:all .15s ease; font-weight:600; }
    .stButton button:hover { border-color:#8bb8d4; color:#245d83; background:#f1f8fc; }
    [data-testid="stChatMessage"] { border:1px solid var(--line); border-radius:16px; background:var(--white); padding:1rem; }
    [data-testid="stChatInput"] textarea { background:var(--white); border:1px solid var(--line); border-radius:15px; }
    .stChatInput button { color:var(--blue-dark) !important; }
    hr { border-color:var(--line); }
    @media (max-width: 640px) { .block-container { padding-top:1rem; } .hero-wrap { border-radius:20px; } .hero-photo,.photo-placeholder { min-height:190px; } }
    footer { visibility:hidden; }
    </style>""",
    unsafe_allow_html=True,
)

st.markdown('<div class="brand"><div class="brand-mark">C</div><div>CampusMate <span style="font-weight:400;color:#70869a">· TECHNOPIA 2.0</span></div></div>', unsafe_allow_html=True)
st.markdown('<div class="hero-wrap"><div class="eyebrow">Presidency University · Bengaluru</div><div class="hero">Your campus, <em>clearer.</em></div><div class="subhead">Ask about academics, exams, placements, hostel, library, administration, or events. Get helpful answers grounded in the university information available to CampusMate.</div><div class="location-chip">Rajanukunte · Yelahanka · Bengaluru</div></div>', unsafe_allow_html=True)

photo_dir = Path(__file__).with_name("assets")
photo_path = next((p for name in ("presidency_campus.jpg", "presidency_campus.jpeg", "presidency_campus.png", "presidency_campus.webp") if (p := photo_dir / name).is_file()), None)
if photo_path:
    st.image(str(photo_path), caption="Presidency University, Bengaluru", use_container_width=True)
else:
    st.markdown('<div class="photo-placeholder"><div><strong>Campus photo</strong><span>An authorized Presidency University campus photo can be placed at <code>assets/presidency_campus.jpg</code>.</span></div></div>', unsafe_allow_html=True)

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
            # Log only safe metadata; SDK exception text can contain request details.
            status = getattr(exc, "status_code", None)
            safe_status = status if isinstance(status, int) else "n/a"
            print(f"CampusMate request failed: {type(exc).__name__} (status={safe_status})")
    st.session_state.messages.append({"role": "assistant", "content": answer})

st.markdown("<div style='text-align:center;color:#899188;font-size:.78rem;margin-top:3rem'>CampusMate · TECHNOPIA 2.0 · Answers grounded in supplied university information</div>", unsafe_allow_html=True)
