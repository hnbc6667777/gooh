#!/usr/bin/env python3
"""
Hoogle MCP Server - A Model Context Protocol server for searching Hoogle API.
"""

import asyncio
import httpx
from bs4 import BeautifulSoup
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

app = Server("hoogle-mcp")

HOOGLE_BASE_URL = "https://hoogle.haskell.org/"


async def search_hoogle(query: str, scope: str = "set:stackage") -> str:
    """Search Hoogle and return parsed results."""
    params = {"hoogle": query, "scope": scope}
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36 Edg/143.0.0.0",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(HOOGLE_BASE_URL, params=params, headers=headers)
        response.raise_for_status()
        return parse_hoogle_results(response.text, query)


def parse_hoogle_results(html_content: str, query: str) -> str:
    """Parse HTML results from Hoogle."""
    soup = BeautifulSoup(html_content, "html.parser")
    results = soup.find_all("div", class_="result")

    if not results:
        return f"No results found for query: {query}"

    output = [f"Hoogle search results for: {query}\n"]
    output.append("=" * 60)

    for i, result in enumerate(results, 1):
        ans_div = result.find("div", class_="ans")
        if not ans_div:
            continue

        link = ans_div.find("a")
        if link:
            name = link.get_text(strip=True)
            url = link.get("href", "")
            output.append(f"\n{i}. {name}")
            if url:
                output.append(f"   URL: {url}")

        from_div = result.find("div", class_="from")
        if from_div:
            from_text = from_div.get_text(strip=True)
            output.append(f"   From: {from_text}")

        doc_div = result.find("div", class_="doc")
        if doc_div:
            doc_text = doc_div.get_text(strip=True)
            if doc_text:
                output.append(f"   Documentation: {doc_text[:200]}...")

    return "\n".join(output)


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available tools."""
    return [
        Tool(
            name="search_hoogle",
            description="Search Hoogle API for Haskell packages, functions, and types",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query (e.g., 'scotty', 'map', 'Maybe')"
                    },
                    "scope": {
                        "type": "string",
                        "description": "Search scope (default: 'set:stackage')",
                        "default": "set:stackage"
                    }
                },
                "required": ["query"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Handle tool calls."""
    if name == "search_hoogle":
        query = arguments.get("query", "")
        scope = arguments.get("scope", "set:stackage")
        result = await search_hoogle(query, scope)
        return [TextContent(type="text", text=result)]
    else:
        raise ValueError(f"Unknown tool: {name}")


async def main():
    """Main entry point."""
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
