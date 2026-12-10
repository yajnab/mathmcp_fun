"""CLI: ask a calculus question in natural language.

Sends the query to an OpenAI-compatible endpoint (OpenRouter by default,
configured via .env) with the MCP server's tools attached, executes any
tool calls against mcp_example.py, and prints the answer.

Usage:
    .venv/bin/python ask.py "what is the derivative of x^2 at x=3?"
    .venv/bin/python ask.py          # interactive prompt
"""

import asyncio
import json
import os
import sys
from pathlib import Path

import httpx
from fastmcp import Client

ROOT = Path(__file__).parent
SERVER = ROOT / "mcp_example.py"


def load_env(path: Path = ROOT / ".env"):
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def mcp_to_openai_tools(mcp_tools):
    return [
        {
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description or "",
                "parameters": t.input_schema,
            },
        }
        for t in mcp_tools
    ]


async def chat(query: str) -> str:
    load_env()
    api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("OPENROUTER_API_KEY")
    base_url = os.environ.get("OPENAI_BASE_URL", "https://openrouter.ai/api/v1")
    model = os.environ.get("MODEL", "openai/gpt-4o-mini")
    if not api_key:
        sys.exit("Set OPENAI_API_KEY in .env first.")

    url = base_url if base_url.rstrip("/").endswith("chat/completions") else base_url.rstrip("/") + "/chat/completions"

    messages = [
        {"role": "system", "content": "You are a calculus assistant. Use the provided tools to compute results."},
        {"role": "user", "content": query},
    ]

    async with Client(SERVER) as mcp, httpx.AsyncClient(timeout=60) as http:
        tools = mcp_to_openai_tools(await mcp.list_tools())

        for attempt in range(10):  # tool-call loop
            resp = await http.post(
                url,
                headers={"Authorization": f"Bearer {api_key}"},
                json={"model": model, "messages": messages, "tools": tools},
            )
            if resp.status_code == 429 and attempt < 2:
                await asyncio.sleep(5)
                continue
            if resp.status_code != 200:
                try:
                    detail = resp.json().get("error", {}).get("message", resp.text)
                except Exception:
                    detail = resp.text
                return f"API error {resp.status_code}: {detail}"
            msg = resp.json()["choices"][0]["message"]
            messages.append(msg)

            if not msg.get("tool_calls"):
                return msg.get("content") or ""

            for call in msg["tool_calls"]:
                name = call["function"]["name"]
                args = json.loads(call["function"]["arguments"] or "{}")
                try:
                    result = await mcp.call_tool(name, args)
                    content = json.dumps(result.data)
                except Exception as e:
                    content = json.dumps({"error": str(e)})
                messages.append({
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "content": content,
                })

        return "Stopped: too many tool calls."


def main():
    query = " ".join(sys.argv[1:]) or input("Query: ")
    print(asyncio.run(chat(query)))


if __name__ == "__main__":
    main()
