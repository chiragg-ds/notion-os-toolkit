"""Build operations dashboard ("cockpit") pages from a layout spec.

A cockpit page typically contains:
    - Hero callout (brand name + tagline)
    - Decision Queue (4 wire-here callouts for filtered DB views)
    - KPI tiles (column-list of 4 single-number views)
    - Active items section (board view)
    - Weekly tasks section
    - Lead follow-ups
    - Agent stream (collapsed toggle for AI agent posts)

The actual filtered views CANNOT be created via Notion API — this builder writes
WIRE HERE callouts with exact filter/group/sort specs the user follows in the UI.

Layout spec (dict):
    {
        "brand_name": "Studio Nuvah",
        "decision_queue": [
            {"label": "Approvals waiting", "db": "Deliverables",
             "filter": "Needs Client Approval = checked", "sort": "Feedback Due Date asc"},
            ...
        ],
        "kpis": [
            {"icon": "🏗️", "label": "Active Projects", "db": "Projects",
             "filter": "Is Active = checked"},
            ...
        ],
        "sections": [
            {"heading": "Active Projects", "db": "Projects",
             "view": "Board", "group_by": "Project Stage",
             "filter": "Is Active = checked", "sort": "Start Date asc"},
            ...
        ],
    }
"""

from .blocks import (callout, columns, divider, h2, h3, heading, paragraph, toggle)
from .client import NotionClient


def wire_callout(label: str, db: str, filter_str: str, sort: str = "",
                 group_by: str = "", view: str = "Linked DB view") -> dict:
    body = f"WIRE HERE → {view} of {db}"
    if filter_str:
        body += f"  ·  filter: {filter_str}"
    if group_by:
        body += f"  ·  group by: {group_by}"
    if sort:
        body += f"  ·  sort: {sort}"
    return callout(f"[{label}]  {body}", emoji="🟧", color="orange_background")


def kpi_tile(icon: str, label: str, db: str, filter_str: str,
             admin_only: bool = False) -> list[dict]:
    admin_note = "  (Admin only)" if admin_only else ""
    return [
        callout(f"{icon} {label}{admin_note}", emoji=icon, color="gray_background"),
        wire_callout(label, db, filter_str, view="List view, hide all props, calc Count all"),
    ]


def build_cockpit_blocks(spec: dict) -> list[dict]:
    blocks: list[dict] = []

    # Hero
    blocks.append(callout(
        f"{spec['brand_name']} — Operations Cockpit",
        emoji="🧭",
        color="blue_background",
    ))
    if spec.get("tagline"):
        blocks.append(paragraph(spec["tagline"], color="gray"))
    blocks.append(divider())

    # Decision Queue
    blocks.append(h2("🎯 Decision Queue"))
    blocks.append(paragraph("Items waiting on a decision right now. Clear these first."))
    for slot in spec.get("decision_queue", []):
        blocks.append(wire_callout(
            slot["label"], slot["db"], slot.get("filter", ""),
            sort=slot.get("sort", ""), group_by=slot.get("group_by", ""),
        ))
    blocks.append(divider())

    # KPIs
    blocks.append(h2("📊 Studio at a Glance"))
    kpis = spec.get("kpis", [])
    if kpis:
        col_lists = [kpi_tile(k["icon"], k["label"], k["db"], k.get("filter", ""),
                              admin_only=k.get("admin_only", False)) for k in kpis]
        blocks.append(columns(*col_lists))
    blocks.append(divider())

    # Sections
    for sect in spec.get("sections", []):
        blocks.append(h2(sect["heading"]))
        if sect.get("intro"):
            blocks.append(paragraph(sect["intro"], color="gray"))
        blocks.append(wire_callout(
            sect["heading"], sect["db"], sect.get("filter", ""),
            sort=sect.get("sort", ""), group_by=sect.get("group_by", ""),
            view=sect.get("view", "Linked DB view"),
        ))
        blocks.append(divider())

    # Agent stream (optional, collapsed)
    if spec.get("agent_stream"):
        agent_blocks = [
            paragraph("AI agents post status updates here. Collapsed by default."),
            wire_callout("Agent posts", "Weekly Status Log", "Posted By = AI Agent",
                         sort="Week Of desc"),
        ]
        blocks.append(toggle("🤖 Agent Stream (collapsed)", children=agent_blocks))

    return blocks


def render_cockpit(client: NotionClient, page_id: str, spec: dict,
                   wipe_existing: bool = True) -> None:
    """Render the cockpit onto an existing page. Optionally wipe non-child-page blocks first."""
    if wipe_existing:
        for child in client.list_children(page_id):
            if child.get("type") not in ("child_page", "child_database"):
                try:
                    client.delete_block(child["id"])
                except Exception:
                    pass

    blocks = build_cockpit_blocks(spec)
    # Notion limit: 100 blocks per append call
    for i in range(0, len(blocks), 90):
        client.append_blocks(page_id, blocks[i:i + 90])
    print(f"Rendered {len(blocks)} blocks onto cockpit page {page_id}")
