"""NotionClient — thin REST wrapper around Notion API 2022-06-28.

Stdlib only (urllib). Handles rate limiting, transient errors, and pagination.
"""

import json
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_BASE = "https://api.notion.com"
NOTION_VERSION = "2022-06-28"

RETRY_CODES = (408, 409, 429, 500, 502, 503, 504)


class NotionAPIError(RuntimeError):
    def __init__(self, code: int, method: str, path: str, body: str):
        super().__init__(f"Notion API error {code} on {method} {path}: {body}")
        self.code = code
        self.method = method
        self.path = path
        self.body = body


class NotionClient:
    def __init__(self, token: str, version: str = NOTION_VERSION):
        self.token = token
        self.version = version

    def request(self, method: str, path: str, payload=None, query=None, retries: int = 3):
        url = f"{API_BASE}{path}"
        if query:
            url = f"{url}?{urlencode(query)}"

        data = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")

        headers = {
            "Authorization": f"Bearer {self.token}",
            "Notion-Version": self.version,
            "Content-Type": "application/json",
        }

        for attempt in range(1, retries + 1):
            req = Request(url, data=data, headers=headers, method=method)
            try:
                with urlopen(req) as resp:
                    raw = resp.read().decode("utf-8")
                    return json.loads(raw) if raw else {}
            except HTTPError as exc:
                body = exc.read().decode("utf-8", errors="replace")
                if attempt < retries and exc.code in RETRY_CODES:
                    time.sleep(0.6 * attempt)
                    continue
                raise NotionAPIError(exc.code, method, path, body) from exc
            except URLError as exc:
                if attempt < retries:
                    time.sleep(0.6 * attempt)
                    continue
                raise RuntimeError(f"Network error on {method} {path}: {exc}") from exc

    # ---------- Pages ----------

    def create_page(self, parent: dict, properties: dict, children: list | None = None,
                    icon: dict | None = None, cover: dict | None = None) -> dict:
        payload = {"parent": parent, "properties": properties}
        if children:
            payload["children"] = children
        if icon:
            payload["icon"] = icon
        if cover:
            payload["cover"] = cover
        return self.request("POST", "/v1/pages", payload)

    def get_page(self, page_id: str) -> dict:
        return self.request("GET", f"/v1/pages/{page_id}")

    def update_page(self, page_id: str, properties: dict | None = None,
                    icon: dict | None = None, archived: bool | None = None) -> dict:
        payload = {}
        if properties is not None:
            payload["properties"] = properties
        if icon is not None:
            payload["icon"] = icon
        if archived is not None:
            payload["archived"] = archived
        return self.request("PATCH", f"/v1/pages/{page_id}", payload)

    # ---------- Databases ----------

    def create_database(self, parent_page_id: str, title: str, properties: dict,
                        icon: dict | None = None) -> dict:
        payload = {
            "parent": {"type": "page_id", "page_id": parent_page_id},
            "title": [{"type": "text", "text": {"content": title}}],
            "properties": properties,
        }
        if icon:
            payload["icon"] = icon
        return self.request("POST", "/v1/databases", payload)

    def get_database(self, database_id: str) -> dict:
        return self.request("GET", f"/v1/databases/{database_id}")

    def update_database(self, database_id: str, properties: dict | None = None,
                        title: list | None = None) -> dict:
        payload = {}
        if properties is not None:
            payload["properties"] = properties
        if title is not None:
            payload["title"] = title
        return self.request("PATCH", f"/v1/databases/{database_id}", payload)

    def query_all(self, db_id: str, filter_payload=None, sorts=None) -> list:
        results, cursor = [], None
        while True:
            payload = {"page_size": 100}
            if cursor:
                payload["start_cursor"] = cursor
            if filter_payload:
                payload["filter"] = filter_payload
            if sorts:
                payload["sorts"] = sorts
            res = self.request("POST", f"/v1/databases/{db_id}/query", payload)
            results.extend(res.get("results", []))
            if not res.get("has_more"):
                break
            cursor = res.get("next_cursor")
        return results

    # ---------- Blocks ----------

    def list_children(self, block_id: str) -> list:
        results, cursor = [], None
        while True:
            query = {"page_size": 100}
            if cursor:
                query["start_cursor"] = cursor
            res = self.request("GET", f"/v1/blocks/{block_id}/children", query=query)
            results.extend(res.get("results", []))
            if not res.get("has_more"):
                break
            cursor = res.get("next_cursor")
        return results

    def append_blocks(self, parent_id: str, children: list) -> dict:
        return self.request("PATCH", f"/v1/blocks/{parent_id}/children", {"children": children})

    def delete_block(self, block_id: str) -> dict:
        return self.request("DELETE", f"/v1/blocks/{block_id}")

    def update_block(self, block_id: str, payload: dict) -> dict:
        return self.request("PATCH", f"/v1/blocks/{block_id}", payload)

    # ---------- Users ----------

    def get_self(self) -> dict:
        return self.request("GET", "/v1/users/me")
