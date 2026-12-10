"""Test client: connects to the MCP server and calls each calculus tool."""

import asyncio
from pathlib import Path

from fastmcp import Client


async def main():
    server = Path(__file__).parent / "mcp_example.py"
    async with Client(server) as client:
        tools = await client.list_tools()
        print("Tools:", [t.name for t in tools])

        r = await client.call_tool(
            "derivative_at", {"expression": "x**2", "x": 3.0}
        )
        print("derivative:", r.data)

        r = await client.call_tool(
            "definite_integral", {"expression": "x**2", "a": 0.0, "b": 1.0}
        )
        print("integral:", r.data)

        r = await client.call_tool(
            "taylor_series", {"expression": "exp(x)", "x0": 0.0, "terms": 4}
        )
        print("taylor:", r.data)

        r = await client.call_tool(
            "find_root", {"expression": "x**2 - 2", "lo": 0.0, "hi": 2.0}
        )
        print("root:", r.data)


if __name__ == "__main__":
    asyncio.run(main())
