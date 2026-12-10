# Calculus MCP Server

A [FastMCP](https://gofastmcp.com) server exposing 4 calculus tools, plus a CLI
(`ask.py`) that lets an LLM (via OpenRouter or any OpenAI-compatible endpoint)
answer natural-language math questions by calling those tools.

## Tools

| Tool | What it does |
|------|--------------|
| `derivative_at` | Numerical derivative of `f(x)` at a point (central difference) |
| `definite_integral` | Definite integral of `f(x)` on `[a, b]` (Simpson's rule) |
| `taylor_series` | Taylor coefficients of `f(x)` around `x0` (numeric nth derivatives) |
| `find_root` | Root of `f(x)` on `[lo, hi]` (bisection) |

Expressions are strings in `x`, e.g. `"x**2"`, `"sin(x)*exp(x)"`, `"log(x) - 1"`.
All `math` module functions are available (`sin`, `cos`, `exp`, `log`, `sqrt`, ...).

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Copy `.env` and fill in your key:

```env
OPENAI_API_KEY=sk-or-v1-...      # OpenRouter key
MODEL=nvidia/nemotron-3.5-lightning:free
OPENAI_BASE_URL=https://openrouter.ai/api/v1/chat/completions
```

Any OpenAI-compatible endpoint works — point `OPENAI_BASE_URL` at a local
Ollama/llama.cpp server, etc.

## Usage

### Ask questions in natural language

```bash
.venv/bin/python ask.py "what is the derivative of x^2 at x=3?"
.venv/bin/python ask.py          # interactive prompt
```

The CLI spins up the MCP server over stdio, hands the tools to the model,
executes tool calls, and prints the final answer.

### Run the server directly

```bash
./run.sh                              # stdio transport
.venv/bin/fastmcp dev mcp_example.py  # dev inspector UI
```

### Smoke-test the tools without an LLM

```bash
.venv/bin/python client.py
```

## Demo examples

Good queries for a live demo — each one exercises a different tool:

```bash
# derivative_at — d/dx(sin(x)·e^x) at x=1  →  e(sin1 + cos1) ≈ 3.756
.venv/bin/python ask.py "differentiate sin(x)*exp(x) at x=1"

# definite_integral — ∫₀^π sin(x) dx = 2
.venv/bin/python ask.py "integrate sin(x) from 0 to pi"

# definite_integral — ∫ x² from 0 to 1 = 1/3
.venv/bin/python ask.py "what is the area under x^2 between 0 and 1?"

# taylor_series — e^x around 0 → coefficients 1, 1, 1/2, 1/6, ...
.venv/bin/python ask.py "give me the taylor series of exp(x) around 0 with 5 terms"

# find_root — √2 ≈ 1.4142
.venv/bin/python ask.py "find a root of x^2 - 2 between 0 and 2"

# find_root — solves cos(x) = x → 0.739085
.venv/bin/python ask.py "solve cos(x) = x on the interval [0, 1]"

# multi-step — uses two tools in one answer
.venv/bin/python ask.py "find the critical point of x^3 - 3x near x=1 by solving where its derivative is zero"
```

Expected answers to check against: `3.756`, `2.0`, `0.3333`,
`[1, 1, 0.5, 1/6, 1/24]`, `1.4142`, `0.7391`, and `x = 1` (f'' > 0 → minimum).

## Files

```
mcp_example.py   # the FastMCP server (4 tools)
ask.py           # CLI: OpenRouter + tool-calling loop
client.py        # direct MCP client smoke test (no LLM)
run.sh           # server launcher
.env             # API key / model / endpoint config
```
