# Calculus MCP Server

A [FastMCP](https://gofastmcp.com) server exposing 4 calculus tools, plus a CLI
(`ask.py`) that lets an LLM (via OpenRouter or any OpenAI-compatible endpoint)
answer natural-language math questions by calling those tools.

## Architecture

```
┌─────────────┐   question    ┌───────────┐   chat completion (tools)   ┌────────────────┐
│   ask.py    │ ────────────► │ OpenRouter│ ──────────────────────────► │  LLM           │
│   (CLI)     │               │ /OpenAI-  │ ◄────────────────────────── │  (tool calls)  │
│             │               │ compat API│        tool_calls           │                │
│             │ ── spawn ──►  ┌───────────┴───┐                          └────────────────┘
│             │  stdio MCP    │ mcp_example.py │
│             │ ◄───────────  │ (4 tools)      │
└─────────────┘  tool results └────────────────┘
```

- **`mcp_example.py`** — FastMCP server. All math is pure Python + `math`
  (no numpy/scipy dependency). Transport: stdio.
- **`ask.py`** — orchestrator. Loads `.env`, spawns the MCP server, converts MCP
  tool schemas to OpenAI `tools` format, runs the tool-calling loop
  (max 10 iterations, retries once on HTTP 429), prints the final message.
- **`client.py`** — minimal FastMCP `Client` smoke test; calls every tool
  directly, no LLM involved.

### Expression evaluation

Tools accept an `expression` string in the variable `x`. It is compiled once and
evaluated with an empty `__builtins__` and a namespace containing only `math`
module members plus `abs` — e.g. `"sin(x)*exp(x)"`, `"x**3 - 2*x"`, `"log(x)"`.
`eval` of arbitrary builtins/imports is not reachable.

## Tool API reference

### `derivative_at(expression, x, dx=1e-5)`

Central difference: `f'(x) ≈ (f(x+dx) − f(x−dx)) / 2dx`.

| Param | Type | Description |
|-------|------|-------------|
| `expression` | string | function of `x` |
| `x` | float | evaluation point |
| `dx` | float | step size |

Returns `{expression, x, derivative}`. Error O(dx²).

### `definite_integral(expression, a, b, n=10000)`

Composite Simpson's rule over `n` subintervals (odd `n` is rounded up).
Error O(h⁴).

Returns `{expression, a, b, integral}`.

### `taylor_series(expression, x0, terms=5)`

Computes `f⁽ⁿ⁾(x0)/n!` for `n = 0..terms−1` using central finite differences of
order `n`: `f⁽ⁿ⁾(x) ≈ Σₖ (−1)ᵏ C(n,k) f(x + (n/2 − k)dx) / dxⁿ`, `dx = 1e-3`.

Returns `{expression, x0, coefficients[], polynomial}` where `polynomial` is a
human-readable string like `1*(x-0)^0 + 1*(x-0)^1 + 0.5*(x-0)^2`.

Accuracy note: high-order numeric differentiation amplifies floating-point
noise; expect ~5–7 significant digits on the higher coefficients.

### `find_root(expression, lo, hi, tol=1e-10)`

Bisection on `[lo, hi]`. Requires `f(lo)` and `f(hi)` to have opposite signs —
raises `ValueError` otherwise (surfaced to the model as a tool error, which it
can recover from by widening the bracket).

Returns `{expression, root, "f(root)"}`.

## Request flow (`ask.py`)

1. `load_env()` reads `.env` into `os.environ` (no override of existing vars).
2. `Client(SERVER)` spawns `mcp_example.py` as a subprocess; `list_tools()`
   returns MCP schemas, converted to OpenAI `{"type": "function", ...}` format.
3. POST `{model, messages, tools}` to `$OPENAI_BASE_URL` (default
   `https://openrouter.ai/api/v1/chat/completions`) with
   `Authorization: Bearer $OPENAI_API_KEY`.
4. For each `tool_calls` entry: `json.loads` the arguments, `mcp.call_tool`,
   append a `{"role": "tool", "tool_call_id", "content"}` message.
5. Loop until the model returns a message with no `tool_calls` (final answer)
   or 10 rounds elapse.

## Configuration (.env)

```env
OPENAI_API_KEY=sk-or-v1-...      # required; OPENROUTER_API_KEY also accepted
MODEL=nvidia/nemotron-3.5-lightning:free
OPENAI_BASE_URL=https://openrouter.ai/api/v1/chat/completions   # or base URL
```

- `OPENAI_BASE_URL` may be given with or without the `/chat/completions` suffix;
  it is normalized. Point it at Ollama (`http://localhost:11434/v1`), llama.cpp,
  LiteLLM, etc. — the model just needs tool-calling support.
- `MODEL` env var also overrides at runtime: `MODEL=... .venv/bin/python ask.py "..."`.
- Free-tier models on OpenRouter are rate-limited; persistent `API error 429`
  means switch model or use a paid key.

## Error handling / limitations

- Tool exceptions are returned to the model as `{"error": "..."}` so it can
  retry or explain, rather than crashing the loop.
- Non-200 API responses print as `API error <code>: <provider message>`; one
  automatic retry on 429.
- Numerical methods are first-order demos, not a CAS: stiff/discontinuous
  functions, singularities inside the bracket, and `dx` tuning can degrade
  accuracy. `find_root` only finds one root per bracket.
- The CLI is single-shot (one query per invocation); no conversation history.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # then add your key
```

## Usage

```bash
.venv/bin/python ask.py "what is the derivative of x^2 at x=3?"
.venv/bin/python ask.py          # interactive prompt
./run.sh                          # raw MCP server (stdio)
.venv/bin/fastmcp dev mcp_example.py   # dev inspector UI
.venv/bin/python client.py        # smoke test, no LLM
```

## Demo examples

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

Expected: `3.756`, `2.0`, `0.3333`, `[1, 1, 0.5, 1/6, 1/24]`, `1.4142`,
`0.7391`, and `x = 1` (minimum).

## Files

```
mcp_example.py   # the FastMCP server (4 tools)
ask.py           # CLI: OpenRouter/OpenAI-compat + tool-calling loop
client.py        # direct MCP client smoke test (no LLM)
run.sh           # server launcher
.env             # API key / model / endpoint config (gitignored)
.env.example     # template
```
