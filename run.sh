#!/usr/bin/env bash
# Start the calculus MCP server (stdio transport by default).
cd "$(dirname "$0")"
exec .venv/bin/python mcp_example.py
