---
name: calculus-mcp
description: Use the calculus MCP tools (derivative_at, definite_integral, taylor_series, find_root) and the ask.py natural-language CLI for this repo.
---

# Calculus MCP

## Overview

`mcp_example.py` is a FastMCP server with 4 tools. `ask.py` is a CLI that lets
an LLM (OpenRouter / any OpenAI-compatible endpoint) answer math questions by
calling them.

## Quick start

```bash
.venv/bin/pip install -r requirements.txt   # if .venv missing: python3 -m venv .venv first
.venv/bin/python client.py                  # verify all 4 tools (no API key needed)
.venv/bin/python ask.py "integrate sin(x) from 0 to pi"
```

Requires `.env` with `OPENAI_API_KEY`, `MODEL`, `OPENAI_BASE_URL`
(see `.env.example`).

## Using the tools

All tools take an `expression` string in variable `x`
(`"x**2"`, `"sin(x)*exp(x)"`, `"log(x) - 1"`). Available functions: everything
in the `math` module plus `abs`.

| Tool | Signature | Notes |
|------|-----------|-------|
| derivative_at | `(expression, x, dx=1e-5)` | central difference |
| definite_integral | `(expression, a, b, n=10000)` | Simpson's rule |
| taylor_series | `(expression, x0, terms=5)` | returns coefficients + readable polynomial |
| find_root | `(expression, lo, hi, tol=1e-10)` | needs opposite signs at `lo`, `hi` |

## Programmatic call

```python
import asyncio
from pathlib import Path
from fastmcp import Client

async def main():
    async with Client(Path("mcp_example.py")) as c:
        r = await c.call_tool("derivative_at", {"expression": "x**2", "x": 3.0})
        print(r.data)  # 6.0

asyncio.run(main())
```

## Gotchas

- `find_root` errors if `f(lo)·f(hi) > 0` — widen the bracket and retry.
- OpenRouter `:free` models are rate-limited; `API error 429` → switch `MODEL`.
- High-order Taylor coefficients lose precision (numeric differentiation).
- Expressions can't use `^` for powers — it's Python syntax: `x**2`, not `x^2`.
