# Job Finder Assistant

An AI-assisted job search tool built with Streamlit and Azure OpenAI. Upload a CV, pick a city/country, and the app extracts your core skills, pulls matching live job postings from the Adzuna API, ranks them by relevance, and generates a tailored CV and cover letter for whichever job you select.

> Live demo: _add your deployed Streamlit URL here once Phase 5 is done_

## How it works

1. **Upload** your CV (PDF or DOCX) and choose a preferred city/country.
2. **Skill extraction** — an Azure OpenAI model reads the CV and extracts your top, reusable skills.
3. **Job search** — those skills are used to query the [Adzuna Jobs API](https://developer.adzuna.com/) for live postings in your chosen location.
4. **Relevance ranking** — the model re-ranks the results and returns the best matches, with structured (schema-validated) output rather than free-text parsing.
5. **Document generation** — pick a job, and the app generates a CV tailored to that posting plus a matching cover letter, both downloadable.

## Tech stack

- **UI**: [Streamlit](https://streamlit.io/)
- **LLM orchestration**: [LangChain](https://python.langchain.com/) (`langchain-openai`, LCEL chains, structured output via Pydantic)
- **LLM provider**: Azure OpenAI (GPT-4o mini deployment)
- **Job data**: [Adzuna Jobs API](https://developer.adzuna.com/)
- **CV parsing**: PyMuPDF (PDF), python-docx (DOCX)
- **Testing**: pytest
- **Linting**: ruff
- **CI**: GitHub Actions

## Project structure

```
JobFinderAssistant/
├── app.py                   # Streamlit entrypoint / stage router
├── orchestrator.py          # Thin dispatcher wiring the UI to core services
├── core/                    # Business logic, no Streamlit imports
│   ├── config.py            # Env loading, logging, shared Azure OpenAI client
│   ├── cv_parser.py         # PDF/DOCX text extraction, input validation
│   ├── skills.py            # Skill extraction (structured output)
│   ├── jobs.py               # Adzuna search + LLM relevance ranking
│   └── documents.py         # Tailored CV + cover letter generation
├── ui/                      # Streamlit-specific rendering
│   ├── sidebar.py
│   ├── styles.py
│   └── stages.py            # One render function per app stage
├── prompts/
│   └── prompts_template.py  # All LLM prompt templates
├── tests/                   # Unit tests (pure-logic functions, mocked I/O)
├── .github/workflows/ci.yml # Lint + test on every push/PR
├── .env.example
└── requirements.txt
```

## Setup

1. **Clone and install**

   ```bash
   git clone https://github.com/Prince-will-Ugwu/JobFinderAssistant.git
   cd JobFinderAssistant
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure environment variables**

   Copy `.env.example` to `.env` and fill in your own credentials:

   ```bash
   cp .env.example .env
   ```

   | Variable | Description |
   |---|---|
   | `AZURE_OPENAI_API_KEY` | API key for your Azure OpenAI resource |
   | `AZURE_OPENAI_ENDPOINT` | e.g. `https://your-resource.openai.azure.com/` |
   | `AZURE_OPENAI_DEPLOYMENT_NAME` | Name of your chat model deployment |
   | `AZURE_OPENAI_API_VERSION` | e.g. `2024-08-01-preview` |
   | `ADZUNA_APP_ID` | From [developer.adzuna.com](https://developer.adzuna.com/) |
   | `ADZUNA_API_KEY` | From [developer.adzuna.com](https://developer.adzuna.com/) |

   > **Never commit `.env` or paste real keys into chat/PRs.** `.gitignore` already excludes it.

3. **Run locally**

   ```bash
   streamlit run app.py
   ```

4. **Run tests**

   ```bash
   pytest -v
   ruff check .
   ```

## Supported locations

Adzuna requires exact location strings per country, so supported cities/countries are explicit, defined in `core/jobs.py::COUNTRY_MAP` / `CITY_MAP`. Currently: United Kingdom (London, Manchester, Birmingham) and United States (New York, Los Angeles, Chicago). Add more by extending those two dicts.

## Known limitations / roadmap

- Location coverage is intentionally small (see above) — worth expanding or replacing with a free-text geocoded lookup.
- No persistence — nothing is saved between sessions; every run starts fresh.
- No automated end-to-end test against the live Adzuna/Azure OpenAI APIs (by design — CI runs offline, unit-level tests only).
- `orchestrator.py` is a dispatcher, not an agentic tool-calling loop — naming reflects that honestly rather than overclaiming "agents."

See `MIGRATION_NOTES.md` for what changed from the original single-file version and why.

## License

MIT — see [LICENSE](LICENSE).
