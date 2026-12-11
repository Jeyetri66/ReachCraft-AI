# ReachCraft AI – AI-Powered Cold Email Generator

ReachCraft AI is an AI-powered application that automates personalized cold email generation using company research and Large Language Models (LLMs). It retrieves relevant company information from the web and uses the gathered context to generate professional outreach emails.

## Project Overview

The application helps users simplify cold email writing by combining web research, information retrieval, and AI-based content generation. Users can review, edit, save, and download the generated email drafts.

## Tech Stack

**Frontend**
- Streamlit – Interactive web interface.

**Backend**
- Python – Core application logic.
- LangChain – Text processing and retrieval workflow.
- Groq API – LLM integration for email generation.
- Tavily API – Web search and company research.

**Database**
- SQLite – Stores generated email drafts.
- SQLAlchemy – Database operations.

## Key Features

- Company research using Tavily API.
- AI-powered personalized cold email generation.
- Context-based email generation using retrieved information.
- Human-in-the-loop review and editing.
- SQLite-based email draft storage.
- Download generated emails as text files.
- Interactive Streamlit interface.

## Prerequisites

Before running this application, make sure you have:

- Python 3.10 or higher
- pip (Python package manager)
- Groq API Key
- Tavily API Key

## Installation

**1. Clone the repository**

```bash
git clone https://github.com/Jeyetri66/ReachCraft-AI.git
cd ReachCraft-AI
```

**2. Create a virtual environment**

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Configure environment variables**

Create a `.env` file in the project root directory:

```env
GROQ_API_KEY=your-groq-api-key
TAVILY_API_KEY=your-tavily-api-key
```

Replace the placeholder values with your actual API keys.

**5. Run the application**

```bash
streamlit run app.py
```

Open the local URL displayed in the terminal, usually `http://localhost:8501`.

## Application Workflow

1. Enter the company or recipient details.
2. Retrieve relevant company information through Tavily.
3. Process the retrieved information to prepare relevant context.
4. Generate a personalized email using the Groq LLM.
5. Review and edit the generated email.
6. Save the draft in SQLite or download it as a text file.

## Project Structure

```text
ReachCraft-AI/
│
├── app.py
├── ai_service.py
├── requirements.txt
├── .env
├── .gitignore
└── README.md
```

## Security

- API keys are stored in environment variables.
- `.env` is excluded from GitHub using `.gitignore`.
- Users review generated email content before using it.


## License

This project is developed for educational and portfolio purposes.
