# 🎫 AI Support Ticket Assistant

An AI-powered assistant that analyzes raw customer complaints and automatically:

- Categorizes the ticket (Billing, Technical Issue, Refund, Login Problem, Delivery, Bug Report, Feature Request, Complaint, General Inquiry)
- Assigns a priority (High / Medium / Low)
- Extracts structured fields into JSON
- Drafts a professional, empathetic support reply with next steps

Built with **Streamlit** for the UI and a pluggable AI layer supporting **Groq** and **Google Gemini** — both genuinely free to use, no credit card required.

## Demo flow

1. Paste a customer complaint into the text area.
2. Click **Analyze Ticket**.
3. Review the category/priority badges, the extracted JSON, and the suggested reply.
4. Export the JSON or copy the reply for use in your ticketing system.

## Project structure

```
support-ticket-assistant/
├── app.py              # Streamlit application (UI + AI logic)
├── requirements.txt    # Python dependencies
├── .env.example        # Template for API keys
└── README.md
```

## Setup

```bash
# 1. Create and activate a virtual environment (recommended)
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure your API key (both options below are free, no card required)
cp .env.example .env
# then edit .env and paste in a key from ONE of:
#   - Groq:          https://console.groq.com/keys
#   - Google Gemini: https://aistudio.google.com/app/apikey
```

## Run

```bash
streamlit run app.py
```

The app opens at `http://localhost:8501`. You can also paste your API key directly into the sidebar at runtime instead of using `.env`.

## Choosing a provider

Use the **AI Provider** dropdown in the sidebar to switch between:

| Provider | Default model | Env var | Get a free key |
|---|---|---|---|
| Groq | `llama-3.3-70b-versatile` | `GROQ_API_KEY` | [console.groq.com/keys](https://console.groq.com/keys) — no card, ~30 req/min |
| Google Gemini | `gemini-2.5-flash` | `GEMINI_API_KEY` | [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey) — no card, 1,500 req/day |

Both are permanent free tiers (rate-limited, not time-limited) — no billing setup needed to run this project. The sidebar also shows a direct link to grab a key for whichever provider is selected. The model name field is editable if you want to point at a different model your account has access to.

## How it works (prompt engineering)

A single system prompt instructs the model to return **strictly valid JSON only** (no markdown fences, no commentary) with these keys:

```json
{
  "customer_name": "",
  "product": "",
  "category": "",
  "priority": "",
  "issue": "",
  "response": ""
}
```

The `response` field is the AI-drafted, ready-to-send customer reply. The app parses this JSON, falls back gracefully on any missing keys, and surfaces clear errors if the model ever returns malformed output (with a retry suggestion) rather than crashing.

## Features

**Core**
- ✅ Text input for customer complaints
- ✅ Automatic categorization
- ✅ Priority assignment (High / Medium / Low)
- ✅ AI-generated professional, empathetic response
- ✅ Structured JSON extraction

**Bonus**
- ✅ Chat history (sidebar, per session)
- ✅ Export JSON (download button)
- ✅ Responsive UI (Streamlit wide layout, columns)
- ✅ Dark mode toggle
- ✅ Loading indicator (spinner during API calls)
- ✅ Error handling (missing key, empty input, invalid JSON, provider/network errors)
- ✅ Multiple AI providers (Groq / Google Gemini, switchable at runtime — both free)

## Notes

- History is kept in Streamlit's session state, so it resets when the server restarts (by design, for a lightweight 1-hour scope — no database dependency).
- No API key is ever hardcoded; it's read from `.env` or entered at runtime in the sidebar (masked input).
