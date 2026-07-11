import streamlit as st
import requests
import time

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Pitch Personaliser",
    page_icon="🎯",
    layout="wide",
)

# ── Styling ────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .stApp { background-color: #0f1117; }
    .block-container { padding-top: 1.5rem; padding-bottom: 1rem; }

    .bubble-user {
        background: #1e3a5f;
        color: #e0f0ff;
        padding: 10px 14px;
        border-radius: 16px 16px 4px 16px;
        margin: 6px 0 6px 40px;
        font-size: 14px;
        line-height: 1.6;
    }
    .bubble-bot {
        background: #1e2130;
        color: #e5e7eb;
        padding: 10px 14px;
        border-radius: 16px 16px 16px 4px;
        margin: 6px 40px 6px 0;
        font-size: 14px;
        line-height: 1.6;
        border-left: 3px solid #4f46e5;
    }
    .chat-label {
        font-size: 10px;
        color: #6b7280;
        margin-bottom: 2px;
        margin-top: 10px;
    }
    .pitch-card {
        background: #0d1f0d;
        border: 1px solid #1a4a1a;
        border-radius: 10px;
        padding: 16px;
        font-size: 13px;
        color: #d1fae5;
        line-height: 1.7;
        white-space: pre-wrap;
    }
    .pain-card {
        background: #1a1a2e;
        border: 1px solid #2d2f5c;
        border-radius: 10px;
        padding: 14px;
        font-size: 13px;
        color: #c4b5fd;
        line-height: 1.6;
        margin-bottom: 12px;
    }
    .score-pill {
        display: inline-block;
        background: #1a3a1a;
        color: #6ee7b7;
        font-size: 11px;
        font-weight: 600;
        padding: 3px 10px;
        border-radius: 20px;
        margin-right: 6px;
        margin-bottom: 8px;
    }
    .stTextInput > div > div > input {
        background: #1e2130;
        color: #f9fafb;
        border: 1px solid #3a3f5c;
        border-radius: 8px;
    }
    .stButton > button {
        background: #4f46e5;
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
    }
    .stButton > button:hover { background: #4338ca; }
    section[data-testid="stSidebar"] {
        background: #1a1c2e;
        border-right: 1px solid #2d2f45;
    }
</style>
""", unsafe_allow_html=True)

# ── Webhook URL -- replace with your production URL ────────────────────────────
N8N_WEBHOOK = "https://YOUR-N8N-INSTANCE.app.n8n.cloud/webhook/pitch-personaliser"

# ── Session state ──────────────────────────────────────────────────────────────
for key, default in {
    "messages": [],
    "stage": "company",
    "company": "",
    "product": "",
    "pitch": "",
    "pain": "",
    "research": "",
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🎯 AI Pitch Personaliser")
    st.markdown("*Powered by Serper + Groq + n8n*")
    st.divider()

    st.markdown("**How it works**")
    steps = [
        ("1", "You name the target company",     "company"),
        ("2", "You describe your product",        "product"),
        ("3", "n8n researches the company",       "generating"),
        ("4", "AI identifies their pain point",   "generating"),
        ("5", "Groq writes a personalised pitch", "done"),
    ]
    for num, label, active_stage in steps:
        is_active = (
            (num == "1" and st.session_state.stage == "company") or
            (num == "2" and st.session_state.stage == "product") or
            (num in ("3", "4") and st.session_state.stage == "generating") or
            (num == "5" and st.session_state.stage == "done")
        )
        colour = "#a78bfa" if is_active else "#4b5563"
        st.markdown(
            f"<div style='font-size:12px;color:{colour};padding:3px 0'>"
            f"<span style='font-weight:600'>{num}.</span> {label}</div>",
            unsafe_allow_html=True,
        )

    st.divider()
    if st.button("🔄 Start over", use_container_width=True):
        for key in ["messages", "stage", "company", "product", "pitch", "pain", "research"]:
            if key in st.session_state:
                del st.session_state[key]
        st.rerun()

    st.divider()
    st.markdown(
        "<p style='font-size:10px;color:#4b5563'>Session 3 · AI Masterclass</p>",
        unsafe_allow_html=True,
    )

# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown("## 🎯 AI Pitch Personaliser")
st.markdown(
    "<p style='color:#6b7280;font-size:13px;margin-top:-10px'>"
    "Answer 2 questions. Get a researched, personalised sales pitch in 20 seconds.</p>",
    unsafe_allow_html=True,
)
st.divider()

# ── Two column layout ──────────────────────────────────────────────────────────
left, right = st.columns([1.1, 0.9])

# ── LEFT: Chat ─────────────────────────────────────────────────────────────────
with left:
    st.markdown(
        "<p style='font-size:12px;color:#6b7280;margin-bottom:8px'>CONVERSATION</p>",
        unsafe_allow_html=True,
    )

    # Opening message
    if not st.session_state.messages:
        st.session_state.messages.append({
            "role": "bot",
            "text": (
                "Hi! I am your AI Pitch Personaliser. I will research your target "
                "company and write a personalised sales pitch in under 30 seconds.\n\n"
                "Just two questions and we are done!\n\n"
                "**Question 1 -- What company do you want to pitch to?**\n"
                "*(e.g. HubSpot, Salesforce, a London agency called Bloom Digital)*"
            ),
        })

    # Render chat history
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            st.markdown(
                f"<div class='chat-label'>You</div>"
                f"<div class='bubble-user'>{msg['text']}</div>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"<div class='chat-label'>AI Pitch Bot</div>"
                f"<div class='bubble-bot'>{msg['text']}</div>",
                unsafe_allow_html=True,
            )

    # ── Input area ─────────────────────────────────────────────────────────────
    if st.session_state.stage != "done":
        placeholder_map = {
            "company":    "Type a company name...",
            "product":    "Describe your product or service...",
            "generating": "Researching and writing your pitch...",
        }
        disabled = st.session_state.stage == "generating"
        placeholder = placeholder_map.get(st.session_state.stage, "")

        user_input = st.text_input(
            "Your message",
            placeholder=placeholder,
            disabled=disabled,
            label_visibility="collapsed",
            key=f"input_{st.session_state.stage}",
        )

        send_col, _ = st.columns([1, 3])
        with send_col:
            send = st.button("Send →", disabled=disabled, use_container_width=True)

        if send and user_input.strip():
            st.session_state.messages.append({"role": "user", "text": user_input.strip()})

            if st.session_state.stage == "company":
                st.session_state.company = user_input.strip()
                st.session_state.messages.append({
                    "role": "bot",
                    "text": (
                        f"Got it -- **{user_input.strip()}**! \n\n"
                        f"**Question 2 -- What product or service are you pitching to them?**\n"
                        f"*(Give me one or two sentences describing what it does)*"
                    ),
                })
                st.session_state.stage = "product"

            elif st.session_state.stage == "product":
                st.session_state.product = user_input.strip()
                st.session_state.messages.append({
                    "role": "bot",
                    "text": (
                        f"Perfect! Now let me do the research.\n\n"
                        f"I am searching Google for the latest news on "
                        f"**{st.session_state.company}**, identifying their pain point, "
                        f"and writing your personalised pitch.\n\n"
                        f"*This takes about 20 seconds...*"
                    ),
                })
                st.session_state.stage = "generating"

            st.rerun()

    # ── Call n8n ───────────────────────────────────────────────────────────────
    if st.session_state.stage == "generating":
        with st.spinner("Researching company and writing pitch..."):
            try:
                resp = requests.post(
                    N8N_WEBHOOK,
                    json={
                        "company": st.session_state.company,
                        "product": st.session_state.product,
                    },
                    timeout=60,
                )
                data = resp.json()
                st.session_state.pitch    = data.get("pitch", "")
                st.session_state.pain     = data.get("pain", "")
                st.session_state.research = data.get("research_summary", "")

            except Exception as e:
                # Demo fallback
                st.session_state.pitch = (
                    f"Hi {st.session_state.company} team,\n\n"
                    f"I have been following your recent growth and it is clear you are "
                    f"scaling fast. That pace can make it challenging to qualify and "
                    f"respond to every enquiry in time.\n\n"
                    f"{st.session_state.product} fixes exactly that -- "
                    f"ensuring no lead is missed, 24/7.\n\n"
                    f"Worth a 15-minute call?"
                )
                st.session_state.pain = (
                    f"{st.session_state.company} is scaling rapidly, making it "
                    f"difficult to qualify and respond to every inbound lead in real time."
                )
                st.session_state.research = f"Demo mode -- error: {str(e)}"

            st.session_state.messages.append({
                "role": "bot",
                "text": (
                    "Your pitch is ready! Check the panel on the right.\n\n"
                    "You can copy it and send it directly. "
                    "Hit **Start over** in the sidebar to pitch another company."
                ),
            })
            st.session_state.stage = "done"
            st.rerun()

# ── RIGHT: Output panel ─────────────────────────────────────────────────────────
with right:
    st.markdown(
        "<p style='font-size:12px;color:#6b7280;margin-bottom:8px'>GENERATED PITCH</p>",
        unsafe_allow_html=True,
    )

    if st.session_state.stage == "done" and st.session_state.pitch:

        # Score pills
        st.markdown(
            "<span class='score-pill'>Research-backed</span>"
            "<span class='score-pill'>Personalised</span>"
            "<span class='score-pill'>Ready to send</span>",
            unsafe_allow_html=True,
        )

        # Pain point card
        if st.session_state.pain:
            st.markdown(
                "<p style='font-size:11px;color:#6b7280;margin-top:10px;margin-bottom:4px'>"
                "PAIN POINT IDENTIFIED BY AI</p>",
                unsafe_allow_html=True,
            )
            st.markdown(
                f"<div class='pain-card'>🔍 {st.session_state.pain}</div>",
                unsafe_allow_html=True,
            )

        # Pitch card
        st.markdown(
            "<p style='font-size:11px;color:#6b7280;margin-bottom:4px'>"
            "YOUR PERSONALISED PITCH</p>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<div class='pitch-card'>{st.session_state.pitch}</div>",
            unsafe_allow_html=True,
        )

        # Copyable version
        st.markdown("<br>", unsafe_allow_html=True)
        with st.expander("📋 Click to copy pitch"):
            st.code(st.session_state.pitch, language=None)

        # Research used
        if st.session_state.research:
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown(
                "<p style='font-size:11px;color:#6b7280;margin-bottom:4px'>"
                "RESEARCH USED TO WRITE THIS PITCH</p>",
                unsafe_allow_html=True,
            )
            st.info(st.session_state.research)

    elif st.session_state.stage == "generating":
        st.markdown(
            "<div style='color:#6b7280;font-size:13px;padding:40px 0;text-align:center'>"
            "Researching and writing...</div>",
            unsafe_allow_html=True,
        )

    else:
        st.markdown(
            "<div style='color:#4b5563;font-size:13px;padding:40px 20px;"
            "text-align:center;border:0.5px dashed #2d2f45;border-radius:10px'>"
            "<p style='font-size:28px;margin-bottom:10px'>🎯</p>"
            "<p style='font-size:14px'>Your personalised pitch will appear here</p>"
            "<p style='font-size:11px;color:#374151;margin-top:6px'>"
            "Answer the 2 questions on the left to get started</p>"
            "</div>",
            unsafe_allow_html=True,
        )
