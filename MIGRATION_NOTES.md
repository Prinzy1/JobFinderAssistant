# Migration notes — from the original single-file version

This refactor is behavior-preserving: the same 4-stage flow (inputs → skills → jobs → generate documents) still works the same way from the user's perspective. What changed under the hood:

## Structure
- `app.py` (~500 lines, UI + logic + CSS mixed) split into `core/` (pure business logic, no Streamlit) and `ui/` (Streamlit rendering only).
- `agents.py` renamed to `orchestrator.py`. It's a dispatcher, not an agentic tool-calling loop — the old name overclaimed what it does.

## Environment variables renamed
Old code read env vars through an indirection (`get_llm_model(openai_api_key="gpt_4_o_mini_AZURE_OPENAI_KEY", ...)` then `os.getenv(that_string)`), which was hard to follow and meant every call site repeated the same four variable names. New names, set directly in `.env`:

| Old | New |
|---|---|
| `gpt_4_o_mini_AZURE_OPENAI_KEY` | `AZURE_OPENAI_API_KEY` |
| `gpt_4_o_mini_AZURE_OPENAI_ENDPOINT` | `AZURE_OPENAI_ENDPOINT` |
| `gpt_4_o_mini_AZURE_OPENAI_DEPLOYMENT_NAME` | `AZURE_OPENAI_DEPLOYMENT_NAME` |
| `gpt_4_o_mini_AZURE_OPENAI_API_VERSION` | `AZURE_OPENAI_API_VERSION` |

**Action needed:** update your `.env` (local) and your Streamlit Cloud secrets (once deployed) to the new names.

## LangChain modernization
- `langchain.chat_models.AzureChatOpenAI` (deprecated) → `langchain_openai.AzureChatOpenAI`.
- `LLMChain` (deprecated) → LCEL (`prompt | llm | parser`).
- `ast.literal_eval()` on raw LLM text output (job ranking) → `.with_structured_output()` with a Pydantic schema. The old approach would throw an unhandled exception on any malformed model output; the new one validates against a schema and fails predictably.

## Bug fixes
- **Skill splitting**: original code did `skills.split(" ")` to build skill cards, which breaks any multi-word skill (e.g. "project management" → two separate cards, "project" and "management"). Skills are now returned as a structured `List[str]` from the LLM call, so multi-word skills stay intact.
- **`parse_jobs` crash on missing fields**: original did `job.get('company', None).get('display_name', None)` — if `company` was absent from the API response, this raises `AttributeError` on `None.get(...)`. Fixed with `job.get("company") or {}`.
- **Unsupported city/country**: original raised a raw `KeyError` if you passed a city/country outside the hardcoded list. Now raises a clear `UnsupportedLocationError` with a message, and the UI surfaces it instead of crashing.
- **Unused dependency**: `chromadb` was in `requirements.txt` but never imported anywhere in the codebase — removed (it's a heavy dependency to carry for nothing).

## Removed
- Debug `print()` statements — replaced with `logging` (see `core/config.py`).
- The heuristic "guess if this line is a section header" formatting logic for the CV preview (fragile, cosmetic) — simplified to plain markdown rendering.

## Requirements pinned
`requirements.txt` now pins version ranges instead of unpinned latest, and adds `pytest`, `pytest-mock`, and `ruff` as dev dependencies so the build is reproducible and CI has something to run.
