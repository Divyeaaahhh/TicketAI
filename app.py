"""
AI Support Ticket Assistant
----------------------------
Accepts a customer complaint, uses an LLM to categorize it, assign a
priority, extract structured fields into JSON, and draft a professional,
empathetic support response.

Run with:  streamlit run app.py
"""

import os
import json
import time
import sqlite3
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# --------------------------------------------------------------------------
# Database — SQLite file, created automatically on first run. No server
# setup needed; the .db file lives next to app.py.
# --------------------------------------------------------------------------
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tickets.db")


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS tickets (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at    TEXT NOT NULL,
            complaint     TEXT NOT NULL,
            customer_name TEXT,
            product       TEXT,
            category      TEXT,
            priority      TEXT,
            issue         TEXT,
            response      TEXT
        )
        """
    )
    conn.commit()
    conn.close()


def save_ticket(complaint: str, data: dict):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        INSERT INTO tickets
            (created_at, complaint, customer_name, product, category, priority, issue, response)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            complaint,
            data.get("customer_name", ""),
            data.get("product", ""),
            data.get("category", ""),
            data.get("priority", ""),
            data.get("issue", ""),
            data.get("response", ""),
        ),
    )
    conn.commit()
    conn.close()


def get_history(limit: int = 50):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM tickets ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def clear_history():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM tickets")
    conn.commit()
    conn.close()


init_db()

# --------------------------------------------------------------------------
# Page config + theming
# --------------------------------------------------------------------------
st.set_page_config(
    page_title="AI Support Ticket Assistant",
    page_icon="🎫",
    layout="wide",
    initial_sidebar_state="expanded",
)

CATEGORIES = [
    "Billing", "Technical Issue", "Refund", "Login Problem", "Delivery",
    "Bug Report", "Feature Request", "Complaint", "General Inquiry",
]
PRIORITIES = ["High", "Medium", "Low"]

PRIORITY_COLOR = {"High": "#e5484d", "Medium": "#f5a623", "Low": "#30a46c"}

# --------------------------------------------------------------------------
# Provider abstraction — Groq and Google Gemini only.
# Both have a genuinely free API tier: no credit card, no trial that expires.
# (Anthropic and OpenAI only offer a small one-time paid-trial credit, not a
# lasting free tier, so they're intentionally left out here.)
# --------------------------------------------------------------------------
PROVIDER_MODELS = {
    "Groq": "llama-3.3-70b-versatile",
    "Google Gemini": "gemini-2.5-flash",
}

SYSTEM_PROMPT = """You are an expert customer support triage assistant.
Given a raw customer complaint, respond with ONLY a single valid JSON object
(no markdown fences, no commentary) with EXACTLY these keys:

{
  "customer_name": "<name if mentioned in the text, else empty string>",
  "product": "<product/service mentioned, else empty string>",
  "category": "<one of: Billing, Technical Issue, Refund, Login Problem, Delivery, Bug Report, Feature Request, Complaint, General Inquiry>",
  "priority": "<one of: High, Medium, Low>",
  "issue": "<one concise sentence summarizing the core issue>",
  "response": "<a professional, empathetic support reply. Acknowledge the issue, apologize where appropriate, explain clear next steps, and keep it under 120 words>"
}

Priority guidance:
- High: account access lost, payment failure, data loss, security concern, service completely down
- Medium: feature not working as expected, delayed delivery, billing discrepancy
- Low: general questions, minor cosmetic issues, feature requests

Return strictly valid JSON. Do not wrap it in markdown code fences."""


def call_gemini(api_key: str, model: str, complaint: str) -> str:
    import google.generativeai as genai
    genai.configure(api_key=api_key)
    client = genai.GenerativeModel(model_name=model, system_instruction=SYSTEM_PROMPT)
    resp = client.generate_content(
        complaint,
        generation_config={"temperature": 0.3, "response_mime_type": "application/json"},
    )
    return resp.text


def call_groq(api_key: str, model: str, complaint: str) -> str:
    from groq import Groq
    client = Groq(api_key=api_key)
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": complaint},
        ],
        temperature=0.3,
    )
    return resp.choices[0].message.content


PROVIDER_FN = {
    "Groq": call_groq,
    "Google Gemini": call_gemini,
}

PROVIDER_ENV_KEY = {
    "Groq": "GROQ_API_KEY",
    "Google Gemini": "GEMINI_API_KEY",
}

PROVIDER_SIGNUP_URL = {
    "Groq": "https://console.groq.com/keys",
    "Google Gemini": "https://aistudio.google.com/app/apikey",
}


def extract_json(raw_text: str) -> dict:
    """Best-effort extraction of a JSON object from a model response."""
    raw_text = raw_text.strip()
    # Strip markdown fences if the model added them anyway
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`")
        if raw_text.lower().startswith("json"):
            raw_text = raw_text[4:]
    start = raw_text.find("{")
    end = raw_text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object found in model response.")
    return json.loads(raw_text[start:end + 1])


# --------------------------------------------------------------------------
# Session state
# --------------------------------------------------------------------------
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False


# --------------------------------------------------------------------------
# Sidebar — settings
# --------------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Settings")

    provider = st.selectbox("AI Provider", list(PROVIDER_MODELS.keys()))
    default_model = PROVIDER_MODELS[provider]
    model = st.text_input("Model", value=default_model)

    env_key_name = PROVIDER_ENV_KEY[provider]
    env_key_value = os.getenv(env_key_name, "")
    api_key = st.text_input(
        f"{provider} API Key",
        value=env_key_value,
        type="password",
        help=f"Reads from {env_key_name} in your .env file by default.",
    )
    st.caption(f"🆓 No card needed — [get a free {provider} key]({PROVIDER_SIGNUP_URL[provider]})")

    st.divider()
    st.session_state.dark_mode = st.toggle("🌙 Dark mode", value=st.session_state.dark_mode)

    st.divider()
    st.subheader("📜 Ticket History")
    db_history = get_history()
    if db_history:
        for row in db_history:
            with st.expander(f"{row['created_at']} — {row.get('category', '—')}"):
                st.caption(row["complaint"][:150] + ("…" if len(row["complaint"]) > 150 else ""))
                st.markdown(f"**Priority:** {row.get('priority','—')}  \n**Customer:** {row.get('customer_name') or '—'}")
        if st.button("🗑️ Clear history", use_container_width=True):
            clear_history()
            st.rerun()
    else:
        st.caption("No tickets analyzed yet.")

# --------------------------------------------------------------------------
# Dark mode CSS
# --------------------------------------------------------------------------
if st.session_state.dark_mode:
    st.markdown(
        """
        <style>
        .stApp { background-color: #0e1117; color: #e6e6e6; }
        .ticket-card { background-color: #1a1d24 !important; border-color: #2d3038 !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    """
    <style>
    .ticket-card {
        border: 1px solid #e0e0e0;
        border-radius: 12px;
        padding: 20px;
        margin-top: 10px;
        background-color: #fafafa;
    }
    .badge {
        display: inline-block;
        padding: 4px 14px;
        border-radius: 999px;
        color: white;
        font-weight: 600;
        font-size: 0.85rem;
        margin-right: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --------------------------------------------------------------------------
# Header
# --------------------------------------------------------------------------
st.title("🎫 AI Support Ticket Assistant")
st.caption("Paste a customer complaint below and let AI triage it — category, priority, structured JSON, and a ready-to-send reply.")

# --------------------------------------------------------------------------
# Main input
# --------------------------------------------------------------------------
complaint = st.text_area(
    "Customer complaint",
    height=160,
    placeholder=(
        "e.g. Hi, my name is Sarah Lopez. I was charged twice for my Pro "
        "subscription this month and I can't log in to check my invoices. "
        "This is really frustrating and I need it resolved before my card "
        "is charged again."
    ),
)

col1, col2 = st.columns([1, 5])
with col1:
    analyze_clicked = st.button("🔍 Analyze Ticket", type="primary", use_container_width=True)

if analyze_clicked:
    if not complaint.strip():
        st.error("Please enter a customer complaint before analyzing.")
    elif not api_key:
        st.error(f"Please provide a {provider} API key in the sidebar (or set {env_key_name} in your .env file).")
    else:
        try:
            with st.spinner("Analyzing complaint with AI…"):
                fn = PROVIDER_FN[provider]
                raw = fn(api_key, model, complaint)
                data = extract_json(raw)

            # Validate / fill defaults so the UI never breaks on partial output
            data.setdefault("customer_name", "")
            data.setdefault("product", "")
            data.setdefault("category", "General Inquiry")
            data.setdefault("priority", "Medium")
            data.setdefault("issue", "")
            data.setdefault("response", "")

            save_ticket(complaint, data)
            st.session_state.last_result = data
            st.session_state.last_complaint = complaint

        except json.JSONDecodeError:
            st.error("The AI response wasn't valid JSON. Please try again — occasionally the model needs a retry.")
        except Exception as e:  # noqa: BLE001 - surface any provider/auth/network error to the user
            st.error(f"Something went wrong: {e}")

# --------------------------------------------------------------------------
# Results
# --------------------------------------------------------------------------
if "last_result" in st.session_state:
    data = st.session_state.last_result
    priority = data.get("priority", "Medium")
    color = PRIORITY_COLOR.get(priority, "#888")

    st.markdown("### 📋 Ticket Summary")
    st.markdown(
        f"""
        <div class="ticket-card">
            <span class="badge" style="background-color:#3b82f6;">{data.get('category','—')}</span>
            <span class="badge" style="background-color:{color};">Priority: {priority}</span>
            <p style="margin-top:14px;"><b>Customer:</b> {data.get('customer_name') or '—'}</p>
            <p><b>Product:</b> {data.get('product') or '—'}</p>
            <p><b>Issue:</b> {data.get('issue') or '—'}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab1, tab2 = st.tabs(["✉️ Suggested Response", "🧾 Extracted JSON"])

    with tab1:
        st.text_area("Draft reply to customer", value=data.get("response", ""), height=180, key="response_box")

    with tab2:
        json_payload = {
            "customer_name": data.get("customer_name", ""),
            "product": data.get("product", ""),
            "category": data.get("category", ""),
            "priority": data.get("priority", ""),
            "issue": data.get("issue", ""),
        }
        st.json(json_payload)
        st.download_button(
            "⬇️ Export JSON",
            data=json.dumps(json_payload, indent=2),
            file_name=f"ticket_{int(time.time())}.json",
            mime="application/json",
            use_container_width=True,
        )

st.divider()
st.caption("Built for the AI Support Ticket Assistant Challenge · Streamlit + Groq/Gemini (both free)")
