"""Optional stdio MCP adapter, run separately from the base AskFlow environment."""
import os

import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("AskFlow")
BASE_URL = os.getenv("ASKFLOW_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


@mcp.tool()
async def ask_webpage(url: str, question: str) -> dict:
    """Answer a question from a public webpage with AskFlow's RAG API."""
    async with httpx.AsyncClient(timeout=90, follow_redirects=False, trust_env=False) as client:
        response = await client.post(BASE_URL + "/api/url/ask",
                                     data={"url": url, "question": question})
        response.raise_for_status()
        return response.json()


@mcp.tool()
async def ask_chat(question: str) -> dict:
    """Ask the existing AskFlow conversational API."""
    async with httpx.AsyncClient(timeout=90, follow_redirects=False, trust_env=False) as client:
        response = await client.post(BASE_URL + "/api/chat", data={"question": question})
        response.raise_for_status()
        return response.json()


if __name__ == "__main__":
    mcp.run(transport="stdio")
