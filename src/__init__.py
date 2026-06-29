"""notion-os-toolkit — provider-agnostic utilities for building Notion workspaces.

Public modules:
    auth            — load NOTION_API_KEY from env, .env, or mcp.json
    client          — NotionClient (REST wrapper w/ retry + pagination)
    provisioner     — create pages + DBs from a YAML spec
    schema_dump     — generate SCHEMA-REFERENCE.md from live workspace
    helper_formulas — patch checkbox helper formulas onto DBs
    cockpit_builder — assemble dashboard pages from a layout spec
    blocks          — block builder helpers (callout, h2, columns, toggle, etc.)
    seeder          — bulk row creation with relation rewiring

Vertical-agnostic. Used by interior-design-os and any future vertical template.
"""

__version__ = "0.1.0"
