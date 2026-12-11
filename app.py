import os
from datetime import datetime
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from tavily import TavilyClient

load_dotenv()

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "data", "coldmail.db")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
engine = create_engine(f"sqlite:///{DB_PATH}", future=True)


def init_db():
    with engine.begin() as conn:
        conn.execute(text("""CREATE TABLE IF NOT EXISTS campaigns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            recipient_name TEXT,
            recipient_email TEXT,
            company TEXT NOT NULL,
            role TEXT,
            sender_name TEXT,
            sender_profile TEXT,
            research TEXT,
            email_subject TEXT,
            email_body TEXT,
            status TEXT DEFAULT 'Draft'
        )"""))


def web_research(company: str, person: str, role: str, api_key: str) -> list[Document]:
    client = TavilyClient(api_key=api_key)
    query = f"{company} company recent news products projects careers {person} {role}".strip()
    response = client.search(query=query, search_depth="advanced", max_results=6, include_answer=True)
    docs = []
    answer = response.get("answer")
    if answer:
        docs.append(Document(page_content=f"Tavily summary: {answer}", metadata={"source": "Tavily summary"}))
    for item in response.get("results", []):
        content = item.get("content", "")
        if content:
            docs.append(Document(page_content=content, metadata={"source": item.get("url", "web result"), "title": item.get("title", "") }))
    return docs


def retrieve_context(docs: list[Document], query: str, top_k: int = 5) -> str:
    """Lightweight retrieval step: split research into chunks and rank by query-term overlap."""
    if not docs:
        return "No web research was returned. Do not invent company facts."
    splitter = RecursiveCharacterTextSplitter(chunk_size=850, chunk_overlap=120)
    chunks = splitter.split_documents(docs)
    terms = {t.lower().strip(".,!?()[]{}\"'") for t in query.split() if len(t) > 2}
    ranked = []
    for doc in chunks:
        body_terms = set(doc.page_content.lower().split())
        score = sum(1 for term in terms if any(term in token for token in body_terms))
        if score:
            ranked.append((score, doc))
    ranked.sort(key=lambda x: x[0], reverse=True)
    chosen = [d for _, d in ranked[:top_k]] or chunks[:top_k]
    return "\n\n".join(f"SOURCE: {d.metadata.get('source','web')}\n{d.page_content}" for d in chosen)


def generate_email(api_key: str, model_name: str, recipient: str, company: str, role: str,
                   sender: str, profile: str, tone: str, context: str) -> tuple[str, str]:
    llm = ChatGroq(model=model_name, groq_api_key=api_key, temperature=0.45)
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert professional outreach writer. Draft a concise, specific, respectful cold email.
Use only factual details supported by the supplied research. Never invent achievements, hiring status, personal connections, or recipient facts.
If research is thin, keep the message general and transparent. Do not claim the sender has experience that is not in their profile.
Return exactly this format:
SUBJECT: <subject>

EMAIL:
<email body>

RESEARCH NOTES:
- <brief source-backed detail used>
- <brief source-backed detail used>"""),
        ("human", """Recipient: {recipient}
Company: {company}
Target role / purpose: {role}
Sender: {sender}
Sender background (use only these facts): {profile}
Tone: {tone}

Retrieved web research (RAG context):
{context}

Write a personalized cold email of 120-170 words with a clear subject, a natural opening, relevant value proposition, and a polite call to action. Avoid generic flattery and exaggerated claims.""")
    ])
    result = (prompt | llm).invoke({"recipient": recipient or "Hiring team", "company": company,
                                   "role": role or "career opportunities", "sender": sender,
                                   "profile": profile, "tone": tone, "context": context})
    raw = result.content if isinstance(result.content, str) else str(result.content)
    subject = "A quick introduction"
    body = raw
    if "SUBJECT:" in raw:
        after = raw.split("SUBJECT:", 1)[1]
        subject = after.splitlines()[0].strip() or subject
    if "EMAIL:" in raw:
        body = raw.split("EMAIL:", 1)[1]
        if "RESEARCH NOTES:" in body:
            body = body.split("RESEARCH NOTES:", 1)[0]
    return subject.strip(), body.strip()


def save_campaign(data: dict) -> int:
    with engine.begin() as conn:
        result = conn.execute(text("""INSERT INTO campaigns
        (created_at, recipient_name, recipient_email, company, role, sender_name, sender_profile,
         research, email_subject, email_body, status)
        VALUES (:created_at,:recipient_name,:recipient_email,:company,:role,:sender_name,:sender_profile,
         :research,:email_subject,:email_body,:status)"""), data)
        return int(result.lastrowid)


init_db()
st.set_page_config(page_title="ReachCraft AI", page_icon="✉️", layout="wide")
st.title("✉️ ReachCraft AI")
st.caption("Agentic web research · RAG · Prompt engineering · Human-reviewed outreach")

with st.sidebar:
    st.header("API configuration")
    groq_key = st.text_input("Groq API key", value=os.getenv("GROQ_API_KEY", ""), type="password")
    tavily_key = st.text_input("Tavily API key", value=os.getenv("TAVILY_API_KEY", ""), type="password")
    model_name = st.text_input("Groq model", value=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"))
    st.caption("Keys are used only for this local session. Keep them private; never commit them to GitHub.")

col1, col2 = st.columns([1, 1])
with col1:
    st.subheader("1. Outreach details")
    recipient = st.text_input("Recipient name", placeholder="e.g. Ananya Rao")
    recipient_email = st.text_input("Recipient email (optional)", placeholder="name@company.com")
    company = st.text_input("Company name", placeholder="e.g. Acme Technologies")
    role = st.text_input("Role / purpose", placeholder="e.g. Software Engineer internship")
    tone = st.selectbox("Email tone", ["Professional and warm", "Concise and direct", "Friendly but formal"])
with col2:
    st.subheader("2. Your profile")
    sender = st.text_input("Your name", placeholder="Your full name")
    profile = st.text_area("Your background", height=185,
        placeholder="Add your degree, skills, projects, experience and what you can contribute. Only include facts you can support.")

st.divider()
if "research_docs" not in st.session_state:
    st.session_state.research_docs = []
if "research_text" not in st.session_state:
    st.session_state.research_text = ""
if "subject" not in st.session_state:
    st.session_state.subject = ""
if "body" not in st.session_state:
    st.session_state.body = ""

left, right = st.columns(2)
with left:
    if st.button("🔎 Research company and recipient", type="secondary", use_container_width=True):
        if not company.strip():
            st.error("Enter a company name first.")
        elif not tavily_key:
            st.error("Add your Tavily API key in the sidebar. Get one at https://tavily.com/")
        else:
            try:
                with st.spinner("Searching the web for relevant context..."):
                    st.session_state.research_docs = web_research(company, recipient, role, tavily_key)
                    st.session_state.research_text = retrieve_context(st.session_state.research_docs, f"{company} {recipient} {role}")
                st.success(f"Research complete: {len(st.session_state.research_docs)} source documents collected.")
            except Exception as e:
                st.error(f"Research failed: {e}")
with right:
    if st.button("✨ Generate personalized cold email", type="primary", use_container_width=True):
        if not groq_key:
            st.error("Add your Groq API key in the sidebar. Get one at https://console.groq.com/keys")
        elif not company.strip() or not sender.strip() or not profile.strip():
            st.error("Please enter company, your name, and your background.")
        else:
            try:
                context = st.session_state.research_text or "No web research available. Do not invent company-specific facts; write a transparent general introduction."
                with st.spinner("Generating a context-aware email..."):
                    st.session_state.subject, st.session_state.body = generate_email(
                        groq_key, model_name, recipient, company, role, sender, profile, tone, context)
                st.success("Draft generated. Review it before sending.")
            except Exception as e:
                st.error(f"Email generation failed: {e}")

if st.session_state.research_text:
    with st.expander("View retrieved research context and sources", expanded=False):
        st.text(st.session_state.research_text)

if st.session_state.body:
    st.divider()
    st.subheader("3. Human review — edit before sending")
    st.session_state.subject = st.text_input("Email subject", value=st.session_state.subject)
    st.session_state.body = st.text_area("Email body", value=st.session_state.body, height=280)
    st.info("Human approval is required. Review names, claims, facts, tone and recipient address before using this email.")
    a, b = st.columns(2)
    with a:
        if st.button("💾 Save approved draft", use_container_width=True):
            try:
                campaign_id = save_campaign({
                    "created_at": datetime.now().isoformat(timespec="seconds"),
                    "recipient_name": recipient, "recipient_email": recipient_email,
                    "company": company, "role": role, "sender_name": sender,
                    "sender_profile": profile, "research": st.session_state.research_text,
                    "email_subject": st.session_state.subject, "email_body": st.session_state.body,
                    "status": "Human-reviewed draft"
                })
                st.success(f"Saved to SQLite database (draft #{campaign_id}).")
            except SQLAlchemyError as e:
                st.error(f"Database save failed: {e}")
    with b:
        st.download_button("⬇️ Download email (.txt)",
            data=f"Subject: {st.session_state.subject}\n\n{st.session_state.body}",
            file_name="cold_email_draft.txt", mime="text/plain", use_container_width=True)

st.divider()
st.subheader("4. Saved drafts")
try:
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT id, created_at, recipient_name, company, role, email_subject, status FROM campaigns ORDER BY id DESC LIMIT 20")).mappings().all()
    if rows:
        st.dataframe([dict(r) for r in rows], use_container_width=True, hide_index=True)
    else:
        st.caption("No saved drafts yet. Generate and save your first reviewed email.")
except SQLAlchemyError as e:
    st.warning(f"Could not load saved drafts: {e}")

st.caption("This demo saves drafts only. It does not automatically send emails. That keeps outreach under your control.")
