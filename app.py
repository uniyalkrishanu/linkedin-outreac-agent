"""
LinkedIn Outreach Agent UI
PDF upload workflow with LinkedIn-style theme.
"""

import base64
import html
import os
import shutil
import sys

import requests
import streamlit as st

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from message_generator import MessageGenerator
from pdf_parser import LinkedInPDFParser
from profile_analyzer import ProfileAnalyzer
from utils import load_config


st.set_page_config(
    page_title="LinkedIn Outreach Agent",
    page_icon="L",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600&family=Source+Serif+4:wght@400;500&display=swap');

    :root {
        --li-white: #FFFFFF;
        --li-bg: #F3F2EF;
        --li-text: #191919;
        --li-muted: #666666;
        --li-blue: #0077B5;
        --li-blue-dark: #005F93;
        --li-border: #D9D9D9;
    }

    .stApp {
        background: linear-gradient(180deg, var(--li-bg) 0%, var(--li-white) 100%);
        color: var(--li-text);
    }

    #MainMenu, footer, header {visibility: hidden;}

    .block-container {
        padding-top: 1rem !important;
        padding-bottom: 1rem !important;
    }
    .stApp > header {
        height: 0 !important;
    }

    .app-header {
        text-align: center;
        padding: 1.5rem 0;
        border-bottom: 1px solid var(--li-border);
        margin-bottom: 1.5rem;
    }
    .app-title {
        font-family: 'Outfit', sans-serif;
        font-size: 1.6rem;
        font-weight: 600;
        color: var(--li-blue);
        letter-spacing: -0.5px;
    }
    .app-sub {
        font-family: 'Outfit', sans-serif;
        color: var(--li-muted);
        font-size: 0.85rem;
        margin-top: 0.3rem;
    }

    .msg-card {
        max-width: 520px;
        margin: 1.5rem auto;
        background: var(--li-white);
        border-radius: 16px;
        box-shadow: 0 4px 24px rgba(0,0,0,0.06);
        overflow: hidden;
        border: 1px solid var(--li-border);
    }

    .msg-header {
        background: var(--li-blue);
        color: #ffffff;
        padding: 0.7rem 1.2rem;
        font-family: 'Outfit', sans-serif;
        font-size: 0.8rem;
        font-weight: 500;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .msg-badge {
        background: rgba(255,255,255,0.2);
        padding: 0.2rem 0.6rem;
        border-radius: 10px;
        font-size: 0.75rem;
    }

    .msg-body {
        padding: 1.5rem 1.8rem;
        font-family: 'Source Serif 4', Georgia, serif;
        font-size: 0.95rem;
        line-height: 1.85;
        color: var(--li-text);
        white-space: pre-wrap;
    }

    .msg-meta {
        padding: 0.8rem 1.5rem;
        background: var(--li-bg);
        border-top: 1px solid var(--li-border);
        font-family: 'Outfit', sans-serif;
        font-size: 0.72rem;
        color: var(--li-muted);
        display: flex;
        justify-content: space-between;
    }

    .done-banner {
        max-width: 520px;
        margin: 0 auto 1rem auto;
        background: #e8f3f8;
        border: 1px solid #c7e0ee;
        border-radius: 10px;
        padding: 0.8rem 1rem;
        font-family: 'Outfit', sans-serif;
        font-size: 0.85rem;
        color: #004c75;
        text-align: center;
    }

    .stTextInput label, .stTextArea label, .stFileUploader label {
        font-family: 'Outfit', sans-serif !important;
        font-size: 0.85rem !important;
        color: var(--li-muted) !important;
        font-weight: 500 !important;
    }
    .stTextInput > div > div > input, .stTextArea > div > div > textarea {
        font-family: 'Outfit', sans-serif !important;
        border-radius: 10px !important;
        border: 1px solid var(--li-border) !important;
    }
    .stFileUploader > div {
        border-radius: 10px !important;
        border: 2px dashed var(--li-border) !important;
        padding: 1.5rem !important;
        background: #ffffff;
    }
    .stFileUploader > div:hover {
        border-color: var(--li-blue) !important;
        background: #f5faff !important;
    }

    .stButton > button,
    [data-testid="stFormSubmitButton"] button {
        font-family: 'Outfit', sans-serif !important;
        color: #ffffff !important;
        background: var(--li-blue) !important;
        border: 1px solid var(--li-blue-dark) !important;
        border-radius: 10px !important;
        font-weight: 500 !important;
        padding: 0.6rem 1.2rem !important;
        transition: all 0.2s ease !important;
    }
    .stButton > button:hover,
    [data-testid="stFormSubmitButton"] button:hover {
        background: var(--li-blue-dark) !important;
        border-color: #004a73 !important;
    }

    [data-testid="column"]:nth-of-type(2) [data-testid="stFormSubmitButton"] button {
        background-color: #f7f7f7 !important;
        color: var(--li-muted) !important;
        border: 1px solid var(--li-border) !important;
    }
    [data-testid="column"]:nth-of-type(2) [data-testid="stFormSubmitButton"] button:hover {
        background-color: #ececec !important;
        color: var(--li-text) !important;
    }

    .divider {
        max-width: 520px;
        margin: 2rem auto;
        border-top: 1px solid var(--li-border);
    }

    .action-bar {
        display: flex;
        gap: 0.8rem;
        padding: 0 1.8rem 1.2rem 1.8rem;
        background: var(--li-white);
    }
    .action-btn {
        font-family: 'Outfit', sans-serif;
        font-size: 0.75rem;
        font-weight: 500;
        padding: 0.4rem 0.8rem;
        border-radius: 8px;
        text-decoration: none !important;
        display: flex;
        align-items: center;
        gap: 0.4rem;
        cursor: pointer;
        transition: all 0.2s;
    }
    .btn-copy {
        background: var(--li-white);
        color: var(--li-muted);
        border: 1px solid var(--li-border);
    }
    .btn-copy:hover {
        background: var(--li-bg);
    }
    .btn-send {
        background: var(--li-blue);
        color: #ffffff !important;
        border: 1px solid var(--li-blue);
    }
    .btn-send:hover {
        background: var(--li-blue-dark);
    }
</style>
""",
    unsafe_allow_html=True,
)


if "messages" not in st.session_state:
    st.session_state.messages = None
if "analysis" not in st.session_state:
    st.session_state.analysis = None
if "url" not in st.session_state:
    st.session_state.url = None
if "name" not in st.session_state:
    st.session_state.name = None
if "parsed_profile" not in st.session_state:
    st.session_state.parsed_profile = None
if "parsed_pdf_name" not in st.session_state:
    st.session_state.parsed_pdf_name = None


def reset_app() -> None:
    st.session_state.messages = None
    st.session_state.analysis = None
    st.session_state.url = None
    st.session_state.name = None
    st.session_state.parsed_profile = None
    st.session_state.parsed_pdf_name = None
    st.rerun()


def get_runtime_provider_and_model(config_dict):
    provider = (os.environ.get("AI_PROVIDER") or config_dict.get("provider") or "ollama").strip().lower()
    model = (os.environ.get("AI_MODEL") or config_dict.get("model") or "").strip()
    return provider, model


def run_ai_preflight(config_dict):
    provider, model = get_runtime_provider_and_model(config_dict)
    errors = []
    notes = []

    if provider == "grok":
        api_key = os.environ.get("GROK_API_KEY") or config_dict.get("grok_api_key")
        if not api_key:
            errors.append("GROK_API_KEY is missing.")
        return {"ready": len(errors) == 0, "provider": provider, "model": model, "errors": errors, "notes": notes}

    if provider == "openai":
        api_key = os.environ.get("OPENAI_API_KEY") or config_dict.get("openai_api_key")
        if not api_key:
            errors.append("OPENAI_API_KEY is missing.")
        return {"ready": len(errors) == 0, "provider": provider, "model": model, "errors": errors, "notes": notes}

    if provider == "ollama":
        if shutil.which("ollama") is None:
            notes.append("Ollama CLI not found in PATH (UI can still work if server is reachable).")

        base_url = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
        try:
            response = requests.get(f"{base_url}/api/tags", timeout=3)
            if response.status_code != 200:
                errors.append(f"Ollama API returned HTTP {response.status_code} at {base_url}.")
            else:
                payload = response.json() if response.content else {}
                models = payload.get("models", []) if isinstance(payload, dict) else []
                available = set()
                for item in models:
                    if isinstance(item, dict):
                        name = str(item.get("name", "")).strip()
                        if name:
                            available.add(name)
                            available.add(name.split(":")[0])

                if model and model not in available:
                    errors.append(f"Ollama model '{model}' is not installed. Run: ollama pull {model}")
        except requests.RequestException:
            errors.append(f"Ollama server is not reachable at {base_url}.")

        return {"ready": len(errors) == 0, "provider": provider, "model": model, "errors": errors, "notes": notes}

    errors.append(f"Unsupported AI provider '{provider}'.")
    return {"ready": False, "provider": provider, "model": model, "errors": errors, "notes": notes}


config = load_config()
company = config.get("company", {})
ai_status = run_ai_preflight(config)

st.markdown(
    f"""
<div class="app-header">
    <div class="app-title">LinkedIn Outreach Agent</div>
    <div class="app-sub">{company.get('name', '')}</div>
</div>
""",
    unsafe_allow_html=True,
)

col1, col2, col3 = st.columns([1, 1.5, 1])

with col2:
    model_label = ai_status["model"] or "default"
    if ai_status["ready"]:
        st.success(f"AI setup ready: {ai_status['provider']} ({model_label})")
        for note in ai_status["notes"]:
            st.caption(f"- {note}")
    else:
        st.warning(f"AI setup incomplete: {ai_status['provider']} ({model_label})")
        for detail in ai_status["errors"]:
            st.caption(f"- {detail}")
        for note in ai_status["notes"]:
            st.caption(f"- {note}")

    with st.form("profile_form"):
        st.markdown(
            """
        <div style="text-align: center; margin-bottom: 1rem;">
            <p style="font-family: 'Outfit', sans-serif; color: #666666; font-size: 0.9rem;">
                Upload a LinkedIn profile PDF (downloaded from LinkedIn)
            </p>
        </div>
        """,
            unsafe_allow_html=True,
        )

        pdf_file = st.file_uploader(
            "LinkedIn Profile PDF",
            type=["pdf"],
            help="Upload the PDF file you downloaded from a LinkedIn profile",
        )

        context = st.text_input("Context", placeholder="Optional: How do you know them?")

        sb1, sb2 = st.columns([2, 1])
        with sb1:
            submitted = st.form_submit_button(
                "Generate Messages",
                use_container_width=True,
                disabled=not ai_status["ready"],
            )
        with sb2:
            reset_clicked = st.form_submit_button("Reset Form", use_container_width=True)
            if reset_clicked:
                reset_app()

if pdf_file is not None:
    if st.session_state.parsed_pdf_name != pdf_file.name or st.session_state.parsed_profile is None:
        with st.spinner("Parsing PDF..."):
            try:
                parser = LinkedInPDFParser()
                parsed = parser.parse_pdf(pdf_file)
                st.session_state.parsed_profile = parsed
                st.session_state.parsed_pdf_name = pdf_file.name

                if parsed.get("success"):
                    st.success(f"PDF parsed successfully. Found: {parsed.get('name') or 'Name not detected'}")
                    if parsed.get("url"):
                        st.info(f"LinkedIn URL: {parsed['url']}")
                else:
                    st.error(f"Error parsing PDF: {parsed.get('error', 'Unknown error')}")
            except Exception as exc:
                st.error(f"Error parsing PDF: {exc}")

if st.session_state.parsed_profile:
    parsed = st.session_state.parsed_profile
    if parsed.get("name") or parsed.get("url"):
        with st.expander("Parsed Profile Information", expanded=False):
            if parsed.get("name"):
                st.write(f"**Name:** {parsed['name']}")
            if parsed.get("url"):
                st.write(f"**LinkedIn URL:** {parsed['url']}")
            if parsed.get("profile_text"):
                st.write(f"**Profile Text:** {len(parsed['profile_text'])} characters extracted")

if submitted:
    parsed = st.session_state.parsed_profile
    if not ai_status["ready"]:
        st.error("AI setup is incomplete. Fix the setup warning above and try again.")
    elif not parsed or not parsed.get("success"):
        st.error("Please upload a valid LinkedIn profile PDF first.")
    elif not parsed.get("profile_text"):
        st.error("Could not extract profile text from PDF. Please try another PDF.")
    else:
        name = parsed.get("name") or "Unknown"
        url = parsed.get("url") or ""
        profile = parsed.get("profile_text")

        with st.spinner("Creating messages..."):
            try:
                analyzer = ProfileAnalyzer(config)
                generator = MessageGenerator(config)
                analysis = analyzer.analyze(profile, name, context or "")
                messages = generator.generate(analysis, context or "", 3)
                st.session_state.analysis = analysis
                st.session_state.messages = messages
                st.session_state.url = url
                st.session_state.name = name
            except Exception as exc:
                st.error(f"Error: {exc}")
                import traceback

                st.code(traceback.format_exc())

if st.session_state.messages:
    analysis = st.session_state.analysis
    messages = st.session_state.messages
    score = analysis.get("relevance_assessment", {}).get("fit_score", 0)

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    if st.session_state.url:
        st.markdown(
            f"""
        <div style="text-align: center; margin-bottom: 1.5rem;">
            <a href="{st.session_state.url}" target="_blank" style="font-family: 'Outfit', sans-serif; font-size: 0.85rem; color: #0077B5; text-decoration: none; border: 1px solid #0077B5; padding: 0.4rem 1.2rem; border-radius: 20px; display: inline-block; transition: all 0.3s; font-weight: 500;">
                View LinkedIn Profile
            </a>
        </div>
        """,
            unsafe_allow_html=True,
        )

    st.markdown(
        f'<div class="done-banner">{len(messages)} messages ready | Fit score: {score}/10</div>',
        unsafe_allow_html=True,
    )

    for i, msg in enumerate(messages):
        text = msg.get("message", "")
        score_val = msg.get("personalization_score", 0)
        hook = msg.get("conversation_hook_used", "-")
        rate = msg.get("estimated_response_rate", "~20%")
        variant_num = i + 1

        b64_text = base64.b64encode(text.encode("utf-8")).decode("ascii")
        text_html = html.escape(text)

        st.markdown(
            f"""
<div class="msg-card">
<div class="msg-header">
<span>Variant {variant_num}</span>
<span class="msg-badge">{score_val}/10</span>
</div>

<div class="msg-body">{text_html}</div>

<div class="action-bar">
<button id="copy-btn-{variant_num}" onclick="
const text = atob('{b64_text}');
if (navigator.clipboard && navigator.clipboard.writeText) {{
    navigator.clipboard.writeText(text).then(() => {{
        const btn = document.getElementById('copy-btn-{variant_num}');
        btn.innerText = 'Copied';
        btn.style.background = '#0077B5';
        btn.style.color = 'white';
        setTimeout(() => {{
            btn.innerText = 'Copy';
            btn.style.background = '#FFFFFF';
            btn.style.color = '#666666';
        }}, 2000);
    }}).catch(() => {{
        alert('Copy failed. Please copy manually.');
    }});
}} else {{
    alert('Clipboard unavailable. Please copy manually.');
}}
" class="action-btn btn-copy">Copy</button>
<a href="{st.session_state.url or '#'}" target="_blank" class="action-btn btn-send">Send Message</a>
</div>

<div class="msg-meta">
<span>Hook: {hook}</span>
<span>Est. response: {rate}</span>
</div>
</div>
""",
            unsafe_allow_html=True,
        )