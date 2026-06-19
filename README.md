# Resume Agent

A personal AI agent for tailoring resumes and tracking job applications. Built with LangGraph — works with any LLM provider.

## What it does

- **Tailor resume** — takes a job description (URL or paste), rewrites your master resume against it for maximum ATS score, exports a PDF
- **Mark as applied** — logs the application to `APPLICATIONS.md` with links to the JD and tailored resume

## Setup

```bash
git clone <repo>
cd job-search-agent
cp .env.example .env   # fill in your API keys
uv sync --extra anthropic   # or: uv sync --extra gemini
```

Place your master resume at `resumes/master_resume.pdf`.

## Run

```bash
uv run python main.py
```

The agent runs as a conversation loop. Type `exit` to quit.

**Example interactions:**
```
You: tailor my resume for https://jobs.example.com/senior-ai-engineer
You: tailor my resume for a job description      # uses data/jd.txt
You: mark as applied
You: what can you help me with?
```

> **Note:** Some job boards (Workday, LinkedIn) block automated URL extraction. For those, paste the JD into `data/jd.txt` before running.

## LLM Provider

This project uses LangChain — install the integration package for your provider and set `LLM_PROVIDER` in `.env`.

| Provider | Install | `LLM_PROVIDER` value |
|----------|---------|----------------------|
| Anthropic (Claude) | `uv sync --extra anthropic` | `anthropic` |
| Google (Gemini) | `uv sync --extra gemini` | `gemini` |
| OpenAI | `uv sync --extra openai` | `openai` |

Any provider with a LangChain integration can be added to `app/utils/llm_factory.py`.

## Configuration

See `.env.example` for the full reference. Key variables:

| Variable | Purpose |
|----------|---------|
| `LLM_PROVIDER` | Provider to use (`anthropic` or `gemini`) |
| `LLM_MODEL_NAME` | Model for resume tailoring |
| `LLM_ROUTER_MODEL_NAME` | Model for intent routing — use a smaller/faster model here |
| `LLM_GENERAL_MODEL_NAME` | Model for general queries |
| `TAVILY_API_KEY` | Web search for job URL extraction |
| `MASTER_RESUME_PATH` | Path to your source resume PDF |

## How it works

```
RouterNode (classifies intent)
    ├── tailor_resume → ResumeFetch → ResumeTailor → PDFExport
    ├── mark_applied  → MarkApplied
    └── general_query → GeneralQuery
```

- Prompts live in `app/prompts/` — edit them to tune behaviour
- `resumes/` — master resume (source) + generated resumes (output)
- `applications/` — per-application folder with JD + resume copy, created on `mark as applied`
- `APPLICATIONS.md` — dashboard of all applications, renderable on GitHub

## Application dashboard

Every time you mark a job as applied, a row is added to `APPLICATIONS.md`:

| Company | Role | Generated | Applied | Resume | JD |
|---------|------|-----------|---------|--------|----|
| Acme | Senior AI Engineer | 2026-06-19 | 2026-06-19 | [Resume](applications/acme_.../resume.pdf) | [JD](applications/acme_.../jd.txt) |

Push to GitHub to view it as a rendered table.
