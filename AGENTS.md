# AGENTS.md

Guidance for AI agents working in this repository.

## Project

Calculus MCP server (FastMCP) + an LLM CLI (`ask.py`) that calls the MCP tools
through an OpenAI-compatible endpoint (OpenRouter by default).

## Environment

- Python 3.13, dependencies in `requirements.txt` (`fastmcp`, `httpx`)
- Virtualenv lives at `.venv/` — always run via `.venv/bin/python` or
  `.venv/bin/pip`; never install into system Python
- `.env` holds the API key/model/endpoint and is gitignored; `.env.example` is
  the template. Never commit `.env` or log its contents.

## Commands

- Smoke test (no LLM, no API key needed):
  `.venv/bin/python client.py`
- Run CLI: `.venv/bin/python ask.py "<query>"`
- Run server: `./run.sh`
- Dev inspector: `.venv/bin/fastmcp dev mcp_example.py`

## Conventions

- MCP tools are pure functions decorated with `@mcp.tool()` in
  `mcp_example.py`; docstrings become the tool descriptions shown to the LLM —
  keep them accurate.
- All math is pure Python (`math` module only) — do not add numpy/scipy.
- Expressions are strings in `x`, evaluated via `_to_callable` with a
  restricted namespace (`math` members + `abs`, empty `__builtins__`). Do not
  widen the eval namespace.
- Keep dependencies minimal; pin in `requirements.txt` via `pip freeze`.

## Testing / verification

- After changing `mcp_example.py`, run `.venv/bin/python client.py` and check
  all 4 tools return sane values (see README "Demo examples" for expected
  numbers).
- After changing `ask.py`, run `.venv/bin/python ask.py "derivative of x^2 at
  x=3"` — expects `6`.
