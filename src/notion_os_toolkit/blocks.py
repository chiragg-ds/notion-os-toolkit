"""Block builder helpers for Notion page content.

Each function returns a single block dict ready to append via NotionClient.append_blocks.
"""


def rt(text: str, annotations: dict | None = None) -> dict:
    """Build a rich_text run."""
    out = {"type": "text", "text": {"content": text}}
    if annotations:
        out["annotations"] = annotations
    return out


def paragraph(text: str, color: str = "default") -> dict:
    return {
        "object": "block",
        "type": "paragraph",
        "paragraph": {"rich_text": [rt(text)], "color": color},
    }


def heading(level: int, text: str, color: str = "default", is_toggleable: bool = False) -> dict:
    if level not in (1, 2, 3):
        raise ValueError(f"heading level must be 1/2/3, got {level}")
    key = f"heading_{level}"
    return {
        "object": "block",
        "type": key,
        key: {
            "rich_text": [rt(text)],
            "color": color,
            "is_toggleable": is_toggleable,
        },
    }


def h1(text, color="default"): return heading(1, text, color)
def h2(text, color="default"): return heading(2, text, color)
def h3(text, color="default"): return heading(3, text, color)


def callout(text: str, emoji: str = "💡", color: str = "gray_background") -> dict:
    return {
        "object": "block",
        "type": "callout",
        "callout": {
            "rich_text": [rt(text)],
            "icon": {"type": "emoji", "emoji": emoji},
            "color": color,
        },
    }


def divider() -> dict:
    return {"object": "block", "type": "divider", "divider": {}}


def bulleted(text: str) -> dict:
    return {
        "object": "block",
        "type": "bulleted_list_item",
        "bulleted_list_item": {"rich_text": [rt(text)]},
    }


def numbered(text: str) -> dict:
    return {
        "object": "block",
        "type": "numbered_list_item",
        "numbered_list_item": {"rich_text": [rt(text)]},
    }


def toggle(text: str, children: list | None = None) -> dict:
    return {
        "object": "block",
        "type": "toggle",
        "toggle": {
            "rich_text": [rt(text)],
            "children": children or [],
        },
    }


def link_to_page(page_id: str) -> dict:
    return {
        "object": "block",
        "type": "link_to_page",
        "link_to_page": {"type": "page_id", "page_id": page_id},
    }


def columns(*column_blocks_lists: list) -> dict:
    """Build a columns block. Each arg is a list of blocks for one column."""
    return {
        "object": "block",
        "type": "column_list",
        "column_list": {
            "children": [
                {"object": "block", "type": "column", "column": {"children": col}}
                for col in column_blocks_lists
            ],
        },
    }


def quote(text: str) -> dict:
    return {
        "object": "block",
        "type": "quote",
        "quote": {"rich_text": [rt(text)]},
    }


def code(text: str, language: str = "plain text") -> dict:
    return {
        "object": "block",
        "type": "code",
        "code": {"rich_text": [rt(text)], "language": language},
    }


def emoji(char: str) -> dict:
    """Convenience: build an emoji icon dict for page.icon or callout.icon."""
    return {"type": "emoji", "emoji": char}
