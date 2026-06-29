"""Resolve Notion API token from one of several sources, in priority order.

Priority:
    1. NOTION_API_KEY env var
    2. NOTION_API_TOKEN env var (alias)
    3. .env file in current working dir
    4. .keys/.env file in current working dir
    5. .vscode/mcp.json → servers["Notion MCP"].env.NOTION_API_KEY

Raises RuntimeError if none found.
"""

import json
import os
from pathlib import Path


def load_token(env_file: Path | None = None, mcp_config: Path | None = None) -> str:
    for var in ("NOTION_API_KEY", "NOTION_API_TOKEN"):
        token = os.environ.get(var, "").strip()
        if token:
            return token

    candidates = []
    if env_file:
        candidates.append(env_file)
    candidates.extend([Path(".env"), Path(".keys/.env")])

    for path in candidates:
        if path.exists():
            for line in path.read_text().splitlines():
                if "=" in line and not line.lstrip().startswith("#"):
                    key, _, val = line.partition("=")
                    if key.strip() in ("NOTION_API_KEY", "NOTION_API_TOKEN"):
                        val = val.strip().strip("'\"")
                        if val:
                            return val
                    elif "=" in line and val.strip():
                        # Legacy single-line .env w/ just the token
                        val = val.strip().strip("'\"")
                        if val.startswith(("ntn_", "secret_")):
                            return val

    mcp = mcp_config or Path(".vscode/mcp.json")
    if mcp.exists():
        try:
            data = json.loads(mcp.read_text())
            token = data["servers"]["Notion MCP"]["env"]["NOTION_API_KEY"].strip()
            if token:
                return token
        except (KeyError, json.JSONDecodeError):
            pass

    raise RuntimeError(
        "No Notion API token found. Set NOTION_API_KEY env var, "
        "create a .env file, or configure .vscode/mcp.json."
    )
