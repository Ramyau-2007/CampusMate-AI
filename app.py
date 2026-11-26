"""Presidency University campus helpdesk Streamlit interface."""

from pathlib import Path
import html

import streamlit as st

from ai_engine import CampusAssistant, MissingAPIKeyError
from knowledge_base import KNOWLEDGE_BASE, KNOWLEDGE_STATUS

try:
    from PIL import Image, ImageChops
except ImportError:  # Streamlit normally installs Pillow; keep a graceful fallback.
    Image = ImageChops = None


st.set_page_config(
    page_title="Presidency University | CampusMate Helpdesk",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

ROOT = Path(__file__).resolve().parent
CAMPUS_IMAGE_PATH = ROOT / "assets" / "presidency_campus.png"


@st.cache_data(show_spinner=False)
def load_brand_assets(image_path: str):
    """Load/crop the supplied campus banner and its embedded wordmark."""
    if Image is None or not Path(image_path).is_file():
        return None, None
    try:
        image = Image.open(image_path).convert("RGB")
        difference = ImageChops.difference(image, Image.new("RGB", image.size, "white"))
        content = difference.getbbox()
        if content:
            image = image.crop((0, content[1], image.width, content[3]))
        # The provided campus banner contains the official Presidency wordmark.
        # Crop it directly from the supplied asset; do not redraw or distort it.
        right = min(image.width, 910)
        bottom = min(image.height, 250)
        logo = image.crop((min(55, image.width - 1), min(35, image.height - 1), right, bottom))
        return image, logo
    except Exception:
        return None, None


CAMPUS_IMAGE, UNIVERSITY_LOGO = load_brand_assets(str(CAMPUS_IMAGE_PATH))

ROBOT_SVG = """
<svg viewBox="0 0 110 110" width="74" height="74" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="CampusMate Robot Assistant">
  <defs>
    <linearGradient id="botBody" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="100%" stop-color="#dceefa"/>
    </linearGradient>
    <linearGradient id="botVisor" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#173d5c"/>
      <stop offset="100%" stop-color="#245879"/>
    </linearGradient>
  </defs>
  <!-- Graduation Cap / Antenna -->
  <line x1="55" y1="10" x2="55" y2="23" stroke="#245879" stroke-width="3.5" stroke-linecap="round"/>
  <circle cx="55" cy="9" r="5" fill="#4b91c1"/>
  <polygon points="33,22 55,14 77,22 55,30" fill="#173d5c"/>
  <!-- Ears -->
  <rect x="13" y="47" width="9" height="22" rx="4.5" fill="#4b91c1"/>
  <rect x="88" y="47" width="9" height="22" rx="4.5" fill="#4b91c1"/>
  <!-- Head -->
  <rect x="20" y="27" width="70" height="58" rx="20" fill="url(#botBody)" stroke="#bfd8ea" stroke-width="2.5"/>
  <!-- Visor -->
  <rect x="29" y="38" width="52" height="28" rx="12" fill="url(#botVisor)"/>
  <!-- Friendly Eyes -->
  <circle cx="43" cy="52" r="4.8" fill="#7fd3ff"/>
  <circle cx="67" cy="52" r="4.8" fill="#7fd3ff"/>
  <circle cx="44.5" cy="50.5" r="1.6" fill="#ffffff"/>
  <circle cx="68.5" cy="50.5" r="1.6" fill="#ffffff"/>
  <!-- Smile -->
  <path d="M46 73 Q55 80 64 73" fill="none" stroke="#173d5c" stroke-width="3" stroke-linecap="round"/>
  <!-- Neck & Shoulders -->
  <rect x="46" y="85" width="18" height="6" rx="3" fill="#bfd8ea"/>
  <path d="M30 105 C30 93, 80 93, 80 105 Z" fill="#245879"/>
</svg>
"""


CATEGORIES = {
    "Academics": {
        "icon": ":material/school:",
        "description": "Academic assistance, faculty advising, and attendance guidance.",
        "intro": "Get help with academic advising, faculty support, and university attendance guidelines.",
        "examples": [
            "Who should I contact for academic assistance?",
            "What does university information say about minimum attendance?",
        ],
    },
    "Examinations": {
        "icon": ":material/event_note:",
        "description": "Timetables, notifications, and official exam channels.",
        "intro": "Find out where examination timetables, schedules, and notifications are published.",
        "examples": [
            "Where are examination timetables and notifications shared?",
            "Are exact upcoming examination dates available here?",
        ],
    },
    "Placements": {
        "icon": ":material/work:",
        "description": "Placement training, career support, and department guidance.",
        "intro": "Explore placement training guidance and who to reach out to for career support.",
        "examples": [
            "Who should I contact about placement training?",
            "What placement opportunities or support are mentioned?",
        ],
    },
    "Hostel": {
        "icon": ":material/apartment:",
        "description": "Hostel assistance and complaint submission guidance.",
        "intro": "Learn how to reach Hostel Administration and submit hostel-related requests.",
        "examples": [
            "Where should I submit a hostel complaint?",
            "Who handles hostel-related issues on campus?",
        ],
    },
    "Library": {
        "icon": ":material/local_library:",
        "description": "Library resources, access, and timing guidance.",
        "intro": "Check what library resource information and access guidance is available.",
        "examples": [
            "What library information and timings are provided?",
            "How can students access library resources?",
        ],
    },
    "Administration": {
        "icon": ":material/assignment_ind:",
        "description": "Certificates, student records, and administrative offices.",
        "intro": "Get guidance on certificates, student records, and administrative office support.",
        "examples": [
            "Who should I contact for certificates and student records?",
            "Where are university event announcements shared?",
        ],
    },
}

DEFAULT_STATE = {
    "student_name": "",
    "messages": [],
    "feedback": {},
    "page": "Home",
    "active_category": "Academics",
    "pending_prompt": None,
    "robot_open": False,
    "theme": "light",
}
for key, value in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = value


def get_theme_tokens(theme: str) -> dict[str, str]:
    if theme == "dark":
        return {
            "paper": "#0f1724",
            "surface": "#172233",
            "soft": "#1d2e45",
            "navy": "#eef4fb",
            "navy_2": "#5aa9e6",
            "ink": "#eef4fb",
            "muted": "#a8bdd2",
            "blue": "#6cb8f0",
            "line": "#2a3b52",
            "shadow": "0 8px 24px rgba(0, 0, 0, .35)",
            "sidebar_bg": "#131d2d",
            "sidebar_text": "#dbe7f3",
            "sidebar_hover": "#1d2b40",
            "sidebar_active_bg": "#213652",
            "sidebar_active_border": "#5aa9e6",
            "user_bubble": "#1e334d",
            "user_border": "#335378",
            "bot_bubble": "#172233",
            "bot_border": "#2a3b52",
            "bot_accent": "#5aa9e6",
            "input_bg": "#121c2b",
            "input_text": "#f0f6fc",
            "placeholder": "#8ca3ba",
            "btn_bg": "#1b293d",
            "btn_hover": "#233650",
            "btn_text": "#eef4fb",
            "primary_bg": "#2d6ea3",
            "primary_hover": "#3a82bd",
            "primary_text": "#ffffff",
            "robot_bg": "linear-gradient(135deg,#1a2c44 0%,#142236 100%)",
            "robot_border": "#324b6b",
            "bubble_border": "#2f4968",
            "footer": "#8ea5bc",
        }
    return {
        "paper": "#f4f8fb",
        "surface": "#ffffff",
        "soft": "#eaf4fb",
        "navy": "#173d5c",
        "navy_2": "#245879",
        "ink": "#132a3e",
        "muted": "#52687a",
        "blue": "#4b91c1",
        "line": "#dbe8f1",
        "shadow": "0 8px 24px rgba(35, 75, 105, .07)",
        "sidebar_bg": "#eaf3f9",
        "sidebar_text": "#23425a",
        "sidebar_hover": "#f7fbfe",
        "sidebar_active_bg": "#ffffff",
        "sidebar_active_border": "#4b91c1",
        "user_bubble": "#eaf4fb",
        "user_border": "#c5dff2",
        "bot_bubble": "#ffffff",
        "bot_border": "#dbe8f1",
        "bot_accent": "#245879",
        "input_bg": "#ffffff",
        "input_text": "#132a3e",
        "placeholder": "#6b8194",
        "btn_bg": "#ffffff",
        "btn_hover": "#f3f9fd",
        "btn_text": "#173d5c",
        "primary_bg": "#245879",
        "primary_hover": "#173d5c",
        "primary_text": "#ffffff",
        "robot_bg": "linear-gradient(135deg,#eaf4fb 0%,#f8fcff 100%)",
        "robot_border": "#cce2f2",
        "bubble_border": "#d4e8f7",
        "footer": "#6f8596",
    }


def apply_theme_css():
    t = get_theme_tokens(st.session_state.theme)
    st.markdown(
        f"""<style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
        :root {{
          --navy:{t['navy']}; --navy-2:{t['navy_2']}; --ink:{t['ink']}; --muted:{t['muted']};
          --blue:{t['blue']}; --blue-soft:{t['soft']}; --line:{t['line']}; --paper:{t['paper']};
          --white:{t['surface']}; --shadow:{t['shadow']};
        }}
        .stApp {{ background:var(--paper) !important; color:var(--ink) !important; font-family:'DM Sans',Arial,sans-serif; }}
        [data-testid="stHeader"] {{ background:transparent !important; }}
        .block-container {{ max-width:1240px; padding-top:1.15rem; padding-bottom:3rem; }}
        h1,h2,h3,h4 {{ font-family:'Manrope','DM Sans',sans-serif !important; color:var(--navy) !important; letter-spacing:-.025em; }}
        .stApp p, .stApp li, .stApp label, .stMarkdown, .stMarkdown p, .stMarkdown li, .stMarkdown strong, .stMarkdown em {{
          color:var(--ink) !important;
        }}
        [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p, .stCaption {{
          color:var(--muted) !important;
        }}
        [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p {{
          color:var(--ink) !important;
        }}
        .top-header {{ padding:0 0 .9rem; margin-bottom:1rem; border-bottom:1px solid var(--line); }}
        .brand-fallback {{ color:var(--navy); font:800 1.1rem/1.1 'Manrope',sans-serif; padding:.55rem .3rem; }}
        .header-kicker {{ color:var(--navy-2); font-size:.68rem; font-weight:700; letter-spacing:.14em; text-transform:uppercase; margin:.2rem 0 .25rem; }}
        .header-title {{ color:var(--navy); font:800 clamp(1.05rem,2vw,1.35rem)/1.2 'Manrope',sans-serif; }}
        .header-tagline {{ color:var(--muted); font-size:.84rem; margin-top:.22rem; }}
        [data-testid="stSidebar"] {{ background:{t['sidebar_bg']} !important; border-right:1px solid var(--line); }}
        [data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] label {{ color:{t['sidebar_text']} !important; }}
        .sidebar-heading {{ color:var(--navy); font:800 1.02rem 'Manrope',sans-serif; padding:.25rem 0 .15rem; }}
        .sidebar-caption {{ color:var(--muted); font-size:.78rem; margin-bottom:.75rem; }}
        [data-testid="stSidebar"] .stButton button {{ text-align:left; justify-content:flex-start; border-color:transparent !important; background:transparent !important; color:{t['sidebar_text']} !important; min-height:42px; }}
        [data-testid="stSidebar"] .stButton button p {{ color:{t['sidebar_text']} !important; }}
        [data-testid="stSidebar"] .stButton button:hover {{ border-color:var(--line) !important; background:{t['sidebar_hover']} !important; color:var(--navy) !important; }}
        [data-testid="stSidebar"] .stButton button[kind="primary"] {{ border-color:{t['sidebar_active_border']} !important; background:{t['sidebar_active_bg']} !important; color:var(--navy) !important; font-weight:700; box-shadow:0 2px 8px rgba(0,0,0,.08); }}
        [data-testid="stSidebar"] .stButton button[kind="primary"] p {{ color:var(--navy) !important; }}
        .hero-panel, .section-panel, [data-testid="stVerticalBlockBorderWrapper"] {{
          background:var(--white) !important; border:1px solid var(--line) !important; border-radius:18px;
          box-shadow:var(--shadow);
        }}
        .eyebrow {{ display:inline-block; padding:6px 10px; border-radius:999px; background:var(--blue-soft); color:var(--navy-2); font-size:.69rem; font-weight:700; letter-spacing:.12em; text-transform:uppercase; }}
        .welcome {{ font:800 clamp(1.6rem,3.4vw,2.45rem)/1.15 'Manrope',sans-serif; letter-spacing:-.04em; color:var(--navy); margin:.75rem 0 .55rem; }}
        .hero-subtitle {{ max-width:520px; color:var(--muted); font-size:1rem; line-height:1.6; }}
        .hero-prompt {{ color:var(--navy-2); font-weight:700; margin-top:.85rem; }}
        [data-testid="stImage"] img {{ border-radius:14px; }}
        .banner-compact [data-testid="stImage"] img {{ max-height:215px; width:100%; object-fit:cover; object-position:center 38%; border:1px solid var(--line); }}
        .photo-fallback {{ min-height:180px; display:flex; align-items:center; justify-content:center; text-align:center; border:1px dashed var(--line); border-radius:14px; background:var(--blue-soft); color:var(--muted); padding:1.4rem; }}
        .section-overline {{ color:var(--blue); font-size:.69rem; font-weight:700; letter-spacing:.14em; text-transform:uppercase; margin:.35rem 0 .25rem; }}
        .section-description {{ color:var(--muted); margin-top:-.2rem; margin-bottom:.9rem; }}
        [data-testid="stVerticalBlockBorderWrapper"] {{ padding:.75rem; }}
        .category-description {{ color:var(--muted); font-size:.82rem; line-height:1.5; padding:0 .45rem .25rem; }}
        .stButton button, [data-testid="stPopover"] > button {{ min-height:42px; border:1px solid var(--line) !important; border-radius:11px; color:{t['btn_text']} !important; background:{t['btn_bg']} !important; font-weight:600; transition:all .15s ease; }}
        .stButton button p, [data-testid="stPopover"] > button p {{ color:{t['btn_text']} !important; }}
        .stButton button:hover, [data-testid="stPopover"] > button:hover {{ color:var(--navy) !important; border-color:var(--blue) !important; background:{t['btn_hover']} !important; }}
        .stButton button[kind="primary"], [data-testid="stFormSubmitButton"] button[kind="primary"] {{ color:{t['primary_text']} !important; background:{t['primary_bg']} !important; border-color:{t['primary_bg']} !important; }}
        .stButton button[kind="primary"] p, [data-testid="stFormSubmitButton"] button[kind="primary"] p {{ color:{t['primary_text']} !important; }}
        .stButton button[kind="primary"]:hover, [data-testid="stFormSubmitButton"] button[kind="primary"]:hover {{ background:{t['primary_hover']} !important; border-color:{t['primary_hover']} !important; }}
        [data-testid="stPopoverBody"] {{ background:var(--white) !important; border:1px solid var(--line) !important; color:var(--ink) !important; }}
        [data-testid="stPopoverBody"] p {{ color:var(--ink) !important; }}
        .robot-card {{ display:flex; align-items:center; gap:1rem; padding:.25rem .2rem; }}
        .robot-avatar {{ flex-shrink:0; display:flex; align-items:center; justify-content:center; width:78px; height:78px; border-radius:20px; background:{t['robot_bg']}; border:1px solid {t['robot_border']}; animation:botFloat 3.6s ease-in-out infinite; }}
        @keyframes botFloat {{ 0%,100% {{ transform:translateY(0px); }} 50% {{ transform:translateY(-4px); }} }}
        .robot-title {{ color:var(--navy); font:700 1.02rem 'Manrope',sans-serif; margin-bottom:.2rem; }}
        .robot-bubble {{ color:var(--ink); font-size:.9rem; line-height:1.5; background:var(--blue-soft); border:1px solid {t['bubble_border']}; border-radius:12px; padding:.6rem .85rem; }}
        .sender-tag {{ font-size:.74rem; font-weight:700; letter-spacing:.04em; text-transform:uppercase; color:var(--navy-2); margin-bottom:.25rem; }}
        [data-testid="stChatMessage"] {{ background:{t['bot_bubble']} !important; border:1px solid {t['bot_border']} !important; border-radius:15px; padding:.95rem 1rem; box-shadow:var(--shadow); color:var(--ink) !important; }}
        [data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li, [data-testid="stChatMessage"] span, [data-testid="stChatMessage"] div {{ color:var(--ink) !important; }}
        [data-testid="stChatMessage"] .sender-tag {{ color:var(--navy-2) !important; }}
        [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {{ background:{t['user_bubble']} !important; border-color:{t['user_border']} !important; }}
        [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {{ background:{t['bot_bubble']} !important; border-left:4px solid {t['bot_accent']} !important; }}
        [data-testid="stForm"] {{ background:var(--white) !important; border:1px solid var(--line) !important; border-radius:15px; padding:1rem; box-shadow:var(--shadow); }}
        [data-baseweb="input"], [data-baseweb="base-input"] {{ background:{t['input_bg']} !important; border-color:var(--line) !important; border-radius:11px !important; }}
        [data-baseweb="input"] input, [data-baseweb="base-input"] input, textarea {{
          background:{t['input_bg']} !important; color:{t['input_text']} !important; -webkit-text-fill-color:{t['input_text']} !important; caret-color:{t['input_text']} !important;
        }}
        [data-baseweb="input"] input::placeholder, textarea::placeholder {{ color:{t['placeholder']} !important; opacity:1 !important; -webkit-text-fill-color:{t['placeholder']} !important; }}
        .helper-note {{ color:var(--muted); font-size:.8rem; margin-top:.5rem; }}
        .feedback-label {{ color:var(--muted); font-size:.8rem; margin:.4rem 0; }}
        .footer-note {{ color:{t['footer']}; text-align:center; font-size:.76rem; padding:1.3rem 0 .3rem; }}
        @media (max-width:700px) {{
          .block-container {{ padding-top:.75rem; }}
          .top-header {{ padding-bottom:.65rem; }}
          .welcome {{ font-size:1.65rem; }}
          .robot-card {{ flex-direction:column; align-items:flex-start; }}
          [data-testid="stSidebar"] {{ min-width:0; }}
        }}
        </style>""",
        unsafe_allow_html=True,
    )


def set_page(page: str, category: str | None = None):
    st.session_state.page = page
    if category:
        st.session_state.active_category = category


def clear_chat():
    st.session_state.messages = []
    st.session_state.feedback = {}
    st.session_state.pending_prompt = None


def logout_student():
    st.session_state.student_name = ""
    st.session_state.messages = []
    st.session_state.feedback = {}
    st.session_state.pending_prompt = None
    st.session_state.page = "Home"
    st.session_state.active_category = "Academics"
    st.session_state.robot_open = False


def queue_question(question: str, category: str | None = None):
    if category:
        st.session_state.active_category = category
    st.session_state.page = "Chat"
    st.session_state.pending_prompt = question.strip()
    st.rerun()


def render_campus_banner(compact: bool = False):
    if compact:
        st.markdown('<div class="banner-compact">', unsafe_allow_html=True)
    if CAMPUS_IMAGE is not None:
        st.image(
            CAMPUS_IMAGE,
            caption="Presidency University · Rajanukunte, Bengaluru",
            width="stretch",
        )
    else:
        st.markdown(
            '<div class="photo-fallback">Presidency University campus image could not be loaded.</div>',
            unsafe_allow_html=True,
        )
    if compact:
        st.markdown("</div>", unsafe_allow_html=True)


def render_header():
    student_name = st.session_state.student_name
    logo_col, title_col, theme_col, profile_col = st.columns([1.25, 3.0, 1.15, 1.3], vertical_alignment="center")
    with logo_col:
        if UNIVERSITY_LOGO is not None:
            st.image(UNIVERSITY_LOGO, width=190, output_format="PNG")
        else:
            st.markdown('<div class="brand-fallback">Presidency<br>University</div>', unsafe_allow_html=True)
    with title_col:
        st.markdown('<div class="header-kicker">Presidency University · Bengaluru</div>', unsafe_allow_html=True)
        st.markdown('<div class="header-title">AI Campus Helpdesk</div>', unsafe_allow_html=True)
        st.markdown('<div class="header-tagline">Ask • Learn • Get Help</div>', unsafe_allow_html=True)
    with theme_col:
        is_dark = st.session_state.theme == "dark"
        theme_label = "☀️ Light Mode" if is_dark else "🌙 Dark Mode"
        if st.button(theme_label, key="theme_toggle_btn", width="stretch"):
            st.session_state.theme = "light" if is_dark else "dark"
            st.rerun()
    with profile_col:
        if student_name:
            with st.popover(student_name, icon=":material/account_circle:", width="stretch"):
                st.markdown(f"**Welcome, {student_name}**")
                st.caption("Student session profile")
                if st.button("Go to Home", key="profile_home", icon=":material/home:", width="stretch"):
                    set_page("Home")
                    st.rerun()
                if st.button("Clear Chat", key="profile_clear", icon=":material/delete_sweep:", width="stretch"):
                    clear_chat()
                    st.toast("Conversation cleared.")
                    st.rerun()
                if st.button("Logout", key="profile_logout", icon=":material/logout:", width="stretch"):
                    logout_student()
                    st.rerun()
        else:
            st.caption("Student Welcome Portal")
    st.markdown('<div class="top-header"></div>', unsafe_allow_html=True)


def render_student_entry():
    render_campus_banner(compact=True)
    st.markdown("<div style='height:.6rem'></div>", unsafe_allow_html=True)
    left_col, right_col = st.columns([1.1, 1], vertical_alignment="center", gap="large")
    with left_col:
        with st.container(border=True):
            st.markdown('<div class="eyebrow">Student Welcome Entry</div>', unsafe_allow_html=True)
            st.markdown('<div class="welcome">Welcome to Presidency University Campus Helpdesk!</div>', unsafe_allow_html=True)
            st.markdown(
                '<div class="hero-subtitle">Enter your first name to personalize your helpdesk session. '
                "This is a quick welcome profile—no password, OTP, or university ID is required.</div>",
                unsafe_allow_html=True,
            )
            st.markdown("<div style='height:.65rem'></div>", unsafe_allow_html=True)
            with st.form("student_entry_form"):
                name_input = st.text_input(
                    "Your Name",
                    placeholder="Enter your name (e.g., Ramya)",
                    max_chars=40,
                )
                submitted = st.form_submit_button(
                    "Continue",
                    icon=":material/arrow_forward:",
                    type="primary",
                    width="stretch",
                )
            if submitted:
                clean_name = name_input.strip()
                if not clean_name:
                    st.warning("Please enter your name before continuing.")
                else:
                    st.session_state.student_name = clean_name
                    st.session_state.page = "Home"
                    st.rerun()
    with right_col:
        with st.container(border=True):
            st.markdown(
                f"""
                <div class="robot-card">
                    <div class="robot-avatar">{ROBOT_SVG}</div>
                    <div>
                        <div class="robot-title">Meet CampusMate Bot</div>
                        <div class="robot-bubble">
                            Hi! I'm CampusMate, your friendly university assistant. Enter your name on the left and I'll help you explore academics, exams, placements, hostel, library, and administration.
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_robot_assistant(location: str):
    student_name = st.session_state.student_name
    greeting = (
        f"Hi {html.escape(student_name)}! I'm CampusMate, your friendly university assistant. "
        "Click below to discover services or try a starter question!"
    )
    with st.container(border=True):
        bot_col, btn_col = st.columns([4.2, 1.5], vertical_alignment="center")
        with bot_col:
            st.markdown(
                f"""
                <div class="robot-card">
                    <div class="robot-avatar">{ROBOT_SVG}</div>
                    <div>
                        <div class="robot-title">CampusMate Bot · Interactive Guide</div>
                        <div class="robot-bubble">{greeting}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with btn_col:
            btn_label = "Hide Bot Guide" if st.session_state.robot_open else "Ask Bot to Guide Me"
            if st.button(
                btn_label,
                key=f"robot_toggle_{location}",
                icon=":material/smart_toy:",
                type="primary" if not st.session_state.robot_open else "secondary",
                width="stretch",
            ):
                st.session_state.robot_open = not st.session_state.robot_open
                st.rerun()

        if st.session_state.robot_open:
            st.markdown(
                f"**CampusMate Bot:** *\"Hi {student_name}! I can help you with academics, examinations, "
                "placements, hostel, library, and administration. Pick a topic below or type any question in your own words!\"*"
            )
            starters = [
                ("Academics", "Who should I contact for academic assistance?"),
                ("Examinations", "Where are examination timetables and notifications shared?"),
                ("Placements", "Who should I contact about placement training?"),
                ("Hostel", "Where should I submit a hostel complaint?"),
            ]
            cols = st.columns(2, gap="small")
            for idx, (cat, q) in enumerate(starters):
                with cols[idx % 2]:
                    if st.button(f"{cat}: {q}", key=f"bot_starter_{location}_{idx}", icon=CATEGORIES[cat]["icon"], width="stretch"):
                        queue_question(q, cat)


def render_sidebar():
    with st.sidebar:
        if UNIVERSITY_LOGO is not None:
            st.image(UNIVERSITY_LOGO, width=190, output_format="PNG")
        else:
            st.markdown('<div class="brand-fallback">Presidency University</div>', unsafe_allow_html=True)
        st.markdown('<div class="sidebar-heading">Campus Helpdesk</div><div class="sidebar-caption">Navigate student services</div>', unsafe_allow_html=True)
        home_type = "primary" if st.session_state.page == "Home" else "secondary"
        if st.button("Home", key="nav_home", icon=":material/home:", type=home_type, width="stretch"):
            set_page("Home")
            st.rerun()
        st.markdown("<div style='height:.25rem'></div>", unsafe_allow_html=True)
        for name, info in CATEGORIES.items():
            nav_type = "primary" if st.session_state.page == "Chat" and st.session_state.active_category == name else "secondary"
            if st.button(name, key=f"nav_{name.lower()}", icon=info["icon"], type=nav_type, width="stretch"):
                set_page("Chat", name)
                st.rerun()
        st.divider()
        if st.button("Clear Chat", key="nav_clear", icon=":material/delete_sweep:", width="stretch"):
            clear_chat()
            st.toast("Conversation cleared.")
            st.rerun()
        if st.button("Logout", key="nav_logout", icon=":material/logout:", width="stretch"):
            logout_student()
            st.rerun()


def render_home():
    student_name = st.session_state.student_name
    with st.container(border=True):
        photo_col, welcome_col = st.columns([1.15, 1], vertical_alignment="center", gap="large")
        with photo_col:
            render_campus_banner(compact=False)
        with welcome_col:
            st.markdown(f'<div class="eyebrow">Welcome, {html.escape(student_name)}!</div>', unsafe_allow_html=True)
            st.markdown('<div class="welcome">Welcome to Presidency University Campus Helpdesk!</div>', unsafe_allow_html=True)
            st.markdown('<div class="hero-subtitle">Your Smart Assistant for all University Queries</div>', unsafe_allow_html=True)
            st.markdown('<div class="hero-prompt">Ask • Learn • Get Help</div>', unsafe_allow_html=True)

    render_robot_assistant("home")

    st.markdown('<div class="section-overline">Find your way</div>', unsafe_allow_html=True)
    st.subheader("How can we help today?")
    st.markdown('<div class="section-description">Choose a service to open its dedicated helpdesk section and chat with CampusMate.</div>', unsafe_allow_html=True)
    names = list(CATEGORIES)
    for start in range(0, len(names), 3):
        cols = st.columns(3, gap="medium")
        for col, name in zip(cols, names[start : start + 3]):
            with col:
                with st.container(border=True):
                    if st.button(name, key=f"shortcut_{name.lower()}", icon=CATEGORIES[name]["icon"], width="stretch"):
                        set_page("Chat", name)
                        st.rerun()
                    st.markdown(f'<div class="category-description">{CATEGORIES[name]["description"]}</div>', unsafe_allow_html=True)

    st.markdown('<div class="section-overline">Ask CampusMate</div>', unsafe_allow_html=True)
    st.subheader("Ask your question")
    with st.form("home_question_form", clear_on_submit=True):
        question_col, send_col = st.columns([5, 1], vertical_alignment="bottom")
        with question_col:
            home_question = st.text_input(
                "Your question",
                placeholder=f"Hi {student_name}, try: Who should I contact for academic assistance?",
                label_visibility="collapsed",
            )
        with send_col:
            submitted = st.form_submit_button("Send", icon=":material/send:", type="primary", width="stretch")
    st.markdown('<div class="helper-note">CampusMate answers from supplied university information and tells you when a detail is unavailable.</div>', unsafe_allow_html=True)
    clear_col, history_col = st.columns([1.2, 4], vertical_alignment="center")
    with clear_col:
        if st.button("Clear Chat", key="home_clear", icon=":material/delete_sweep:"):
            clear_chat()
            st.toast("Conversation cleared.")
            st.rerun()
    with history_col:
        if st.session_state.messages:
            st.caption(f"You have {len(st.session_state.messages) // 2} exchange(s) in your current conversation.")
    if submitted and home_question.strip():
        queue_question(home_question, "Academics")


def render_feedback(message_index: int):
    current = st.session_state.feedback.get(message_index)
    if current:
        st.caption("Thanks for your feedback.")
        return
    st.markdown('<div class="feedback-label">Was this helpful?</div>', unsafe_allow_html=True)
    yes_col, no_col, _ = st.columns([1.2, 1.2, 5])
    with yes_col:
        if st.button("Yes", key=f"feedback_yes_{message_index}", icon=":material/thumb_up:"):
            st.session_state.feedback[message_index] = "yes"
            st.toast("Thanks for your feedback.")
            st.rerun()
    with no_col:
        if st.button("No", key=f"feedback_no_{message_index}", icon=":material/thumb_down:"):
            st.session_state.feedback[message_index] = "no"
            st.toast("Thanks for your feedback.")
            st.rerun()


def render_chat():
    category = st.session_state.active_category
    student_name = st.session_state.student_name
    cat_info = CATEGORIES[category]

    render_campus_banner(compact=True)

    nav_col, title_col, clear_col = st.columns([1.3, 4.1, 1.3], vertical_alignment="center")
    with nav_col:
        if st.button("Back to Home", key="chat_back_home", icon=":material/arrow_back:", width="stretch"):
            set_page("Home")
            st.rerun()
    with title_col:
        st.markdown('<div class="section-overline">Student services</div>', unsafe_allow_html=True)
        st.title(f"{category} Helpdesk")
    with clear_col:
        if st.button("Clear Chat", key="chat_clear", icon=":material/delete_sweep:", width="stretch"):
            clear_chat()
            st.toast("Conversation cleared.")
            st.rerun()

    st.markdown(f'<div class="section-description">{cat_info["intro"]}</div>', unsafe_allow_html=True)

    if KNOWLEDGE_STATUS != "ready":
        st.info("University information is not loaded yet. CampusMate will identify answers that are unavailable.")

    render_robot_assistant("chat")

    st.markdown("**Example questions for this section:**")
    ex_cols = st.columns(len(cat_info["examples"]), gap="small")
    for idx, example_q in enumerate(cat_info["examples"]):
        with ex_cols[idx]:
            if st.button(example_q, key=f"example_{category.lower()}_{idx}", icon=cat_info["icon"], width="stretch"):
                queue_question(example_q, category)

    st.markdown("#### Conversation")
    if not st.session_state.messages:
        with st.chat_message("assistant", avatar="🤖"):
            st.markdown(f"**CampusMate:** Hi {student_name}! Ask any question about **{category}** below, or click one of the example questions above to begin.")

    latest_assistant = max((i for i, m in enumerate(st.session_state.messages) if m["role"] == "assistant"), default=-1)
    for index, message in enumerate(st.session_state.messages):
        if message["role"] == "user":
            with st.chat_message("user", avatar="👤"):
                st.markdown(f'<div class="sender-tag">{html.escape(student_name)}</div>', unsafe_allow_html=True)
                st.markdown(message["content"])
        else:
            with st.chat_message("assistant", avatar="🤖"):
                st.markdown('<div class="sender-tag">CampusMate Assistant</div>', unsafe_allow_html=True)
                st.markdown(message["content"])
                if index == latest_assistant:
                    render_feedback(index)

    with st.form("chat_composer_form", clear_on_submit=True):
        input_col, send_col = st.columns([5.2, 1.1], vertical_alignment="bottom")
        with input_col:
            typed_prompt = st.text_input(
                "Ask a question",
                placeholder=f"Hi {student_name}, type your {category.lower()} question and press Enter or click Send…",
                label_visibility="collapsed",
            )
        with send_col:
            send_clicked = st.form_submit_button("Send", icon=":material/send:", type="primary", width="stretch")

    prompt = typed_prompt.strip() if send_clicked and typed_prompt.strip() else st.session_state.pop("pending_prompt", None)
    if prompt and prompt.strip():
        clean_prompt = prompt.strip()
        history_before = list(st.session_state.messages)
        st.session_state.messages.append({"role": "user", "content": clean_prompt})
        with st.chat_message("user", avatar="👤"):
            st.markdown(f'<div class="sender-tag">{html.escape(student_name)}</div>', unsafe_allow_html=True)
            st.markdown(clean_prompt)
        with st.chat_message("assistant", avatar="🤖"):
            st.markdown('<div class="sender-tag">CampusMate Assistant</div>', unsafe_allow_html=True)
            try:
                with st.spinner("Checking university information…"):
                    assistant = CampusAssistant(KNOWLEDGE_BASE)
                    answer = assistant.answer(
                        clean_prompt,
                        history_before,
                        student_name=student_name,
                        category=category,
                    )
                st.markdown(answer)
            except MissingAPIKeyError:
                answer = "CampusMate is not connected yet. Add your Groq API key to the local `.env` file, then restart the app."
                st.info(answer)
            except Exception as exc:
                status = getattr(exc, "status_code", None)
                safe_status = status if isinstance(status, int) else "n/a"
                err_name = type(exc).__name__
                if err_name == "AuthenticationError" or safe_status == 401:
                    answer = "Authentication with the Groq AI service failed (HTTP 401). Please check `GROQ_API_KEY` in your local `.env` file."
                elif err_name == "RateLimitError" or safe_status == 429:
                    answer = "The Groq AI service is temporarily rate-limited (HTTP 429). Please wait a moment and try again."
                elif err_name in ("APIConnectionError", "APITimeoutError"):
                    answer = f"Could not connect to the Groq AI service ({err_name}). Please check your internet connection and try again."
                elif safe_status != "n/a":
                    answer = f"The Groq AI service returned an error ({err_name}, HTTP {safe_status}). Please try again or check the configured model."
                else:
                    answer = f"The helpdesk encountered an unexpected error ({err_name}). Please try again."
                st.error(answer)
                # Do not print SDK exception text; it may contain request details.
                print(f"CampusMate request failed: {err_name} (status={safe_status})")
        st.session_state.messages.append({"role": "assistant", "content": answer})
        st.rerun()


apply_theme_css()

if st.session_state.student_name:
    render_sidebar()

render_header()

if not st.session_state.student_name:
    render_student_entry()
elif st.session_state.page == "Home":
    render_home()
else:
    render_chat()

st.markdown('<div class="footer-note">Presidency University · Bengaluru · CampusMate AI Campus Helpdesk</div>', unsafe_allow_html=True)
