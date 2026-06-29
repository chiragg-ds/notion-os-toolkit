"""Dump live schema for any set of Notion DBs as canonical reference.

Outputs:
    SCHEMA-REFERENCE.md   — human-readable, one table per DB
    schema-reference.json — machine-readable catalog

Usage (programmatic):
    from notion_os_toolkit import auth, client, schema_dump
    token = auth.load_token()
    db_ids = {"Projects": "39433ae8-...", "Tasks": "36b97f6f-..."}
    schema_dump.dump(client.NotionClient(token), db_ids,
                     out_dir=Path("./notion-os"), brand_name="My Studio")
"""

import json
import time
from pathlib import Path

from .client import NotionClient


def summarize_property(prop: dict) -> dict:
    ptype = prop.get("type")
    out = {"type": ptype}

    if ptype in ("select", "status"):
        opts = prop.get(ptype, {}).get("options", [])
        out["options"] = [o["name"] for o in opts]
    elif ptype == "multi_select":
        opts = prop.get("multi_select", {}).get("options", [])
        out["options"] = [o["name"] for o in opts]
    elif ptype == "formula":
        out["formula"] = prop.get("formula", {}).get("expression", "")
    elif ptype == "relation":
        rel = prop.get("relation", {})
        out["relation"] = {
            "database_id": rel.get("database_id"),
            "type": rel.get("type"),
        }
    elif ptype == "rollup":
        rr = prop.get("rollup", {})
        out["rollup"] = {
            "relation_property_name": rr.get("relation_property_name"),
            "rollup_property_name": rr.get("rollup_property_name"),
            "function": rr.get("function"),
        }
    elif ptype == "number":
        out["format"] = prop.get("number", {}).get("format")
    return out


def _md_table(rows: list[dict], headers: list[str]) -> str:
    out = ["| " + " | ".join(headers) + " |"]
    out.append("|" + "|".join("---" for _ in headers) + "|")
    for r in rows:
        cells = [str(r.get(h, "")).replace("|", "\\|").replace("\n", " ") for h in headers]
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def dump(client: NotionClient, db_ids: dict[str, str], out_dir: Path,
         brand_name: str = "Workspace") -> dict:
    """Query each DB by ID, write SCHEMA-REFERENCE.md + schema-reference.json.

    Returns the catalog dict.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "schema-reference.json"
    md_path = out_dir / "SCHEMA-REFERENCE.md"

    catalog = {}
    print(f"Querying {len(db_ids)} databases...")

    for name, db_id in db_ids.items():
        print(f"  {name} ({db_id})")
        try:
            db = client.get_database(db_id)
        except Exception as e:
            print(f"    ERROR: {e}")
            catalog[name] = {"id": db_id, "error": str(e)}
            continue

        props = {pname: summarize_property(pdata)
                 for pname, pdata in db.get("properties", {}).items()}
        catalog[name] = {"id": db_id, "properties": props}
        time.sleep(0.2)

    json_path.write_text(json.dumps(catalog, indent=2))
    print(f"Wrote {json_path}")

    md = [
        f"# {brand_name} — Live Schema Reference",
        "",
        "> Auto-generated from Notion API. Regenerate via `notion_os_toolkit.schema_dump`.",
        f"> Generated: {time.strftime('%Y-%m-%d %H:%M')}",
        "",
        "**Use this file before writing any filter, view spec, formula, or rollup.**",
        "Property names + select option values must match exactly.",
        "",
        "---",
        "",
    ]

    for name in sorted(catalog.keys()):
        entry = catalog[name]
        md.append(f"## {name}")
        md.append("")
        md.append(f"ID: `{entry['id']}`")
        md.append("")
        if "error" in entry:
            md.append(f"ERROR: {entry['error']}")
            md.append("")
            continue

        rows = []
        for pname, pdata in entry["properties"].items():
            row = {"Property": f"`{pname}`", "Type": pdata["type"], "Options / Detail": ""}
            if "options" in pdata:
                row["Options / Detail"] = ", ".join(f"`{o}`" for o in pdata["options"])
            elif "formula" in pdata:
                row["Options / Detail"] = f"`{pdata['formula'][:80]}`"
            elif "relation" in pdata:
                row["Options / Detail"] = f"→ DB `{pdata['relation']['database_id']}`"
            elif "rollup" in pdata:
                rr = pdata["rollup"]
                row["Options / Detail"] = (
                    f"rollup via `{rr['relation_property_name']}` "
                    f"→ `{rr['rollup_property_name']}` ({rr['function']})"
                )
            elif "format" in pdata and pdata["format"]:
                row["Options / Detail"] = pdata["format"]
            rows.append(row)

        md.append(_md_table(rows, ["Property", "Type", "Options / Detail"]))
        md.append("")

    md_path.write_text("\n".join(md))
    print(f"Wrote {md_path}")
    print(f"Done. {len(catalog)} DBs catalogued.")
    return catalog
