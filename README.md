# 🤖 Autonomous AI Business Document Agent

An intelligent, autonomous agent that transforms natural-language requests into professional Microsoft Word (.docx) business documents — powered by **LangChain**, **Groq LLMs**, and **FastAPI**.

---

## 📖 Overview

This project is **not** a simple text generator. It is a fully autonomous AI agent that:

1. **Understands** a free-form user request
2. **Plans** an execution strategy (document type, sections, assumptions)
3. **Executes** the plan by writing each section sequentially with full context
4. **Reviews** its own output for quality, completeness, and consistency
5. **Self-corrects** by regenerating only the sections that failed review
6. **Generates** a professionally formatted Word document
7. **Returns** the result through a REST API

---

## 🏗️ Architecture

```
User Request (POST /agent)
         │
         ▼
┌─────────────────┐
│  Planner Agent   │  Analyse request → detect doc type → generate plan
└────────┬────────┘
         │ structured JSON plan
         ▼
┌─────────────────┐
│  Executor Agent  │  Generate each section sequentially with context
└────────┬────────┘
         │ completed sections
         ▼
┌─────────────────┐
│  Reviewer Agent  │  Inspect quality → PASS / FAIL with feedback
└────────┬────────┘
         │
    ┌────┴────┐
    │  FAIL?  │──yes──▶ Regenerate only affected sections → re-review
    └────┬────┘
         │ no (PASS)
         ▼
┌─────────────────┐
│  Doc Generator   │  python-docx → professional .docx file
└────────┬────────┘
         │
         ▼
    API Response
```

### Key Design Decisions

| Concern | Decision |
|---|---|
| LLM Provider | Groq (ChatGroq) via LangChain |
| Prompt Management | Separated into `prompts/` — no inline prompt strings |
| LLM Instance | Singleton pattern — instantiated once, reused everywhere |
| Agent Communication | Pure function calls with structured I/O (dicts) |
| Self-Correction | Reviewer identifies failing sections; executor regenerates only those |
| Document Formatting | python-docx with headings, bullet lists, professional spacing |

---

## 🔄 Reflection / Self-Review Implementation

The agent implements a **reflection loop** that ensures document quality:

1. After the **Executor Agent** generates all sections, the **Reviewer Agent** inspects the complete document.
2. The reviewer evaluates **7 quality criteria**: completeness, consistency, formatting, duplicated content, missing sections, conclusion quality, and assumption strength.
3. If the reviewer returns `FAIL`, it provides **section-level feedback** — each issue specifies the exact section title and a description of what needs to change.
4. The **Executor Agent** then receives only the failing sections along with the reviewer's feedback. It regenerates **only those sections**, preserving all passing content.
5. The document is reviewed again. This loop runs up to **1 additional time** (configurable via `MAX_REVIEW_RETRIES` in `config.py`) to prevent infinite loops.
6. If the reviewer still reports issues after all retries, the agent proceeds with the best available content rather than failing entirely.

This approach avoids wasteful full-document regeneration and converges on quality incrementally.

---

## 📦 Tech Stack

| Technology | Purpose |
|---|---|
| Python 3.11+ | Runtime |
| FastAPI | REST API framework |
| LangChain | LLM orchestration & prompt templates |
| Groq (ChatGroq) | LLM inference (fast, high-quality) |
| python-docx | Word document generation |
| Pydantic | Request / response validation |
| python-dotenv | Environment variable management |
| uvicorn | ASGI server |

---

## 🚀 Installation

### 1. Clone the repository

```bash
cd project
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate      # macOS / Linux
# venv\Scripts\activate       # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and add your Groq API key:

```
GROQ_API_KEY=gsk_your_key_here
MODEL_NAME=llama-3.3-70b-versatile
```

---

## ▶️ Running

```bash
uvicorn app:app --reload
```

The server starts at `http://127.0.0.1:8000`.

---

## 🧪 API Examples

### Health Check

```bash
curl http://127.0.0.1:8000/
```

Response:

```json
{
  "message": "Autonomous AI Agent Running"
}
```

### Generate a Document

```bash
curl -X POST http://127.0.0.1:8000/agent \
  -H "Content-Type: application/json" \
  -d '{"request": "Create a business proposal for a SaaS analytics platform targeting mid-market companies"}'
```

Response:

```json
{
  "status": "success",
  "plan": [
    "Identify target market and key pain points",
    "Define the product value proposition",
    "Outline pricing strategy",
    "..."
  ],
  "assumptions": [
    "The target market consists of companies with 100-1000 employees",
    "..."
  ],
  "document_type": "Business Proposal",
  "document_path": "generated_docs/business_proposal_20260703_193012.docx"
}
```

### Interactive Docs

Visit `http://127.0.0.1:8000/docs` for the auto-generated Swagger UI.

---

## 📂 Folder Structure

```
project/
├── app.py                          # FastAPI entry point & pipeline orchestration
├── config.py                       # Environment variables, paths, logging setup
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variable template
├── README.md                       # This file
├── generated_docs/                 # Output directory for .docx files
├── agents/
│   ├── __init__.py
│   ├── planner.py                  # Planner Agent – request analysis & planning
│   ├── executor.py                 # Executor Agent – section-by-section writing
│   └── reviewer.py                 # Reviewer Agent – quality inspection
├── prompts/
│   ├── __init__.py
│   ├── planner_prompt.py           # ChatPromptTemplate for the planner
│   ├── executor_prompt.py          # ChatPromptTemplate for the executor
│   └── reviewer_prompt.py         # ChatPromptTemplate for the reviewer
├── schemas/
│   ├── __init__.py
│   ├── request.py                  # Pydantic request model
│   └── response.py                 # Pydantic response models
└── services/
    ├── __init__.py
    ├── llm_service.py              # Singleton ChatGroq + invoke helper
    └── document_generator.py       # python-docx document builder
```

---

## 🔮 Future Improvements

- **Streaming responses** – stream section generation progress via WebSockets
- **Template library** – predefined document templates (RFP, SOW, NDA, etc.)
- **Multi-model support** – swap between Groq, OpenAI, Anthropic at runtime
- **Document upload** – accept reference documents for context-aware generation
- **Caching layer** – cache plans for similar requests to reduce LLM calls
- **Authentication** – API key or OAuth2 for production deployment
- **Async task queue** – Celery/Redis for long-running generation jobs
- **PDF export** – generate PDF alongside .docx
- **Version history** – track document revisions and diffs

---

## 📝 License

This project is provided as-is for demonstration and evaluation purposes.
