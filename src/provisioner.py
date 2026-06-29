"""Provision Notion workspace (section pages + databases) from a YAML spec.

Idempotent: if a page or DB with the same title already exists under the target
parent, skips creation and reuses the existing ID. Returns a mapping of all
created/found page + DB IDs for downstream seeding.

Spec format (YAML):

    root_page_id: <page where everything hangs>
    sections:
      - title: CRM
        icon: 👥
        intro: "Pipeline & people"
        databases:
          - name: Leads
            icon: 🎯
            properties:
              Lead Name: {title: {}}
              Lead Stage:
                select:
                  options: ["Initial Contact", "Won", "Lost"]
              Lead Source: {select: {options: ["Referral", "Website"]}}

Run:
    from notion_os_toolkit import auth, client, provisioner
    nc = client.NotionClient(auth.load_token())
    ids = provisioner.provision_from_yaml(nc, "db-spec.yaml")
    # ids = {"sections": {"CRM": "..."}, "databases": {"Leads": "..."}}
"""

import json
from pathlib import Path

from .client import NotionClient


def _load_yaml(path: str | Path):
    try:
        import yaml
    except ImportError:
        raise RuntimeError("PyYAML required: pip install pyyaml")
    return yaml.safe_load(Path(path).read_text())


def find_child_page(client: NotionClient, parent_id: str, title: str) -> str | None:
    for child in client.list_children(parent_id):
        if child.get("type") == "child_page":
            child_title = child.get("child_page", {}).get("title", "")
            if child_title == title:
                return child["id"]
    return None


def find_child_database(client: NotionClient, parent_id: str, title: str) -> str | None:
    for child in client.list_children(parent_id):
        if child.get("type") == "child_database":
            db_title = child.get("child_database", {}).get("title", "")
            if db_title == title:
                return child["id"]
    return None


def ensure_page(client: NotionClient, parent_id: str, title: str,
                icon: str | None = None) -> str:
    existing = find_child_page(client, parent_id, title)
    if existing:
        return existing
    payload = {
        "parent": {"page_id": parent_id},
        "properties": {"title": [{"type": "text", "text": {"content": title}}]},
    }
    if icon:
        payload["icon"] = {"type": "emoji", "emoji": icon}
    resp = client.request("POST", "/v1/pages", payload)
    return resp["id"]


def ensure_database(client: NotionClient, parent_page_id: str, name: str,
                    properties: dict, icon: str | None = None) -> str:
    existing = find_child_database(client, parent_page_id, name)
    if existing:
        _add_missing_properties(client, existing, properties)
        return existing
    icon_dict = {"type": "emoji", "emoji": icon} if icon else None
    resp = client.create_database(parent_page_id, name, properties, icon=icon_dict)
    return resp["id"]


def _add_missing_properties(client: NotionClient, db_id: str, target_props: dict) -> None:
    current = client.get_database(db_id)
    existing_names = set(current.get("properties", {}).keys())
    update_payload = {}
    for name, schema in target_props.items():
        if name in existing_names:
            continue
        # Skip title-type re-adds (each DB has exactly one title property)
        if isinstance(schema, dict) and "title" in schema:
            continue
        update_payload[name] = schema
    if update_payload:
        client.update_database(db_id, properties=update_payload)


def provision_from_yaml(client: NotionClient, spec_path: str | Path,
                        out_path: str | Path | None = None) -> dict:
    spec = _load_yaml(spec_path)
    return provision(client, spec, out_path)


def provision(client: NotionClient, spec: dict,
              out_path: str | Path | None = None) -> dict:
    root = spec["root_page_id"]
    sections_out: dict[str, str] = {}
    databases_out: dict[str, str] = {}

    print(f"Provisioning under root {root}")

    for section in spec.get("sections", []):
        title = section["title"]
        page_id = ensure_page(client, root, title, icon=section.get("icon"))
        sections_out[title] = page_id
        print(f"  Section: {title} → {page_id}")

        for db in section.get("databases", []):
            name = db["name"]
            db_id = ensure_database(
                client, page_id, name,
                properties=db.get("properties", {}),
                icon=db.get("icon"),
            )
            databases_out[name] = db_id
            print(f"    DB: {name} → {db_id}")

    ids = {"root_page_id": root, "sections": sections_out, "databases": databases_out}

    if out_path:
        Path(out_path).write_text(json.dumps(ids, indent=2))
        print(f"Wrote {out_path}")

    return ids
