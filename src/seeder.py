"""Bulk row seeder for Notion databases.

Loads JSON seed files and creates rows. Supports:
    - Setting select/multi-select/checkbox/date/number/rich_text/title properties
    - Marking rows as templates (Is Template checkbox)
    - Template-group → page-id mapping for relation rewiring (e.g. Tasks Dependencies)

Seed file format:
    [
      {"title": "Task action text", "properties": {
        "Task Category": {"select": "Civil Works"},
        "Project Stage": {"select": "Flooring and Wet Areas"},
        "Applicable Scopes": {"multi_select": ["Full Home Interior"]},
        "Is Template": {"checkbox": true},
        "Template Group": {"rich_text": "civil-04"},
        "Depends On Groups": {"rich_text": "design-03,measure-02"}
      }},
      ...
    ]

Run:
    from notion_os_toolkit import auth, client, seeder
    nc = client.NotionClient(auth.load_token())
    seeder.seed_from_json(nc, db_id="...", title_property="Task Action",
                          seed_path="seeds/task_templates.json")
"""

import json
import time
from pathlib import Path

from .client import NotionClient


def _build_property(spec: dict) -> dict:
    """Convert seed-file property spec to Notion API payload shape."""
    if "select" in spec:
        return {"select": {"name": spec["select"]}}
    if "multi_select" in spec:
        return {"multi_select": [{"name": v} for v in spec["multi_select"]]}
    if "checkbox" in spec:
        return {"checkbox": bool(spec["checkbox"])}
    if "date" in spec:
        return {"date": {"start": spec["date"]}}
    if "number" in spec:
        return {"number": spec["number"]}
    if "rich_text" in spec:
        return {"rich_text": [{"type": "text", "text": {"content": spec["rich_text"]}}]}
    if "url" in spec:
        return {"url": spec["url"]}
    if "email" in spec:
        return {"email": spec["email"]}
    if "phone_number" in spec:
        return {"phone_number": spec["phone_number"]}
    if "relation" in spec:
        page_ids = spec["relation"]
        if isinstance(page_ids, str):
            page_ids = [page_ids]
        return {"relation": [{"id": pid} for pid in page_ids]}
    raise ValueError(f"Unsupported seed property spec: {spec}")


def _build_title(text: str) -> dict:
    return {"title": [{"type": "text", "text": {"content": text}}]}


def seed_from_json(client: NotionClient, db_id: str, title_property: str,
                   seed_path: str | Path, throttle_seconds: float = 0.15) -> list[dict]:
    """Create rows from a JSON seed file. Returns list of created pages (raw API responses)."""
    seeds = json.loads(Path(seed_path).read_text())
    return seed_rows(client, db_id, title_property, seeds, throttle_seconds)


def seed_rows(client: NotionClient, db_id: str, title_property: str,
              rows: list[dict], throttle_seconds: float = 0.15) -> list[dict]:
    created = []
    for i, row in enumerate(rows, 1):
        props = {title_property: _build_title(row["title"])}
        for name, spec in row.get("properties", {}).items():
            props[name] = _build_property(spec)
        page = client.create_page({"database_id": db_id}, props)
        created.append(page)
        if i % 20 == 0:
            print(f"  seeded {i}/{len(rows)}")
        time.sleep(throttle_seconds)
    print(f"  seeded {len(rows)}/{len(rows)} total")
    return created


def rewire_relations_by_group(client: NotionClient, created_rows: list[dict],
                              group_property: str, depends_property: str,
                              relation_property: str) -> int:
    """Second pass: walk created rows, parse Depends-On-Groups text, set relation IDs.

    For each row R:
        if R has a non-empty depends_property (comma-separated group ids):
            look up matching rows in created_rows by group_property
            set R's relation_property to those page IDs

    Returns count of rows updated.
    """
    group_to_id: dict[str, str] = {}
    for row in created_rows:
        gp = row.get("properties", {}).get(group_property, {})
        gp_text = "".join(r.get("plain_text", "") for r in gp.get("rich_text", []))
        if gp_text:
            group_to_id[gp_text.strip()] = row["id"]

    updated = 0
    for row in created_rows:
        dp = row.get("properties", {}).get(depends_property, {})
        dp_text = "".join(r.get("plain_text", "") for r in dp.get("rich_text", []))
        if not dp_text.strip():
            continue
        deps = [g.strip() for g in dp_text.split(",") if g.strip()]
        rel_ids = [group_to_id[d] for d in deps if d in group_to_id]
        if not rel_ids:
            continue
        client.update_page(
            row["id"],
            properties={relation_property: {"relation": [{"id": rid} for rid in rel_ids]}},
        )
        updated += 1
        time.sleep(0.15)

    print(f"  rewired relations on {updated} rows")
    return updated
