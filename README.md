# ReachCraft AI

A local, human-reviewed AI outreach assistant demonstrating web research, retrieval-augmented generation (RAG), prompt engineering, LangChain, Groq and SQLite persistence.

## Features
- Search public web context for a target company/person/role using Tavily.
- Convert search results into LangChain documents and split them into retrievable chunks.
- Retrieve relevant chunks for the outreach task and pass them as grounded context to the language model.
- Generate a concise, personalized cold email using a structured prompt.
- Edit and review the generated email before saving it.
- Save drafts, research context, metadata and review status in SQLite.
- Download the approved draft as a text file.

## Stack
- Python + Streamlit UI
- LangChain documents, text splitters and prompt templates
- Tavily Search API for web research
- Groq API (`openai/gpt-oss-20b`) for email generation
- SQLite + SQLAlchemy for persistence

## Setup (Windows)
1. Install Python 3.10 or newer.
2. Open this folder in VS Code.
3. In the terminal run:
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   streamlit run app.py
   ```
4. Get API keys:
   - Groq: https://console.groq.com/keys
   - Tavily: https://app.tavily.com/
5. Enter both keys in the app sidebar. Alternatively copy `.env.example` to `.env` and fill in the keys.

## Workflow
1. Enter recipient, company, target role, and your own factual profile.
2. Click **Research company and recipient**.
3. Inspect retrieved sources/context.
4. Click **Generate personalized cold email**.
5. Edit and verify every claim, then click **Save approved draft** or download it.

## Notes
- The app does not send email automatically. The human-review gate is intentional; verify the recipient address and every factual claim before sending manually.
- Search coverage depends on Tavily results. The retrieval step uses chunking and query-term relevance ranking over the collected web documents; it is a lightweight local retriever, not a hosted vector database.
- Groq model availability and free-tier limits can change. The default model is `openai/gpt-oss-20b`; check your Groq console if a quota or model error occurs.
- Never commit API keys or `.env` to GitHub. `.env` is ignored by Git.
- This is an original implementation of the workflow described in the project brief, not a byte-for-byte copy of another person's repository.
