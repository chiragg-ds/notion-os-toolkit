"""Patch checkbox helper formulas onto Notion databases.

Use this to collapse complex multi-condition filters into single-checkbox lookups,
so dashboard view filters become one-click in the Notion UI.

CRITICAL gotcha handled: Notion formulas cannot reference another formula property
in date comparisons (returns 400 "Type error with formula"). When chaining is needed,
inline the underlying date column computation. Example:

    ❌ not empty(prop("Feedback Due Date")) and prop("Feedback Due Date") < now()
    ✅ not empty(prop("Issued Date")) and dateAdd(prop("Issued Date"), 4, "days") < now()

Usage:
    from notion_os_toolkit import auth, client, helper_formulas
    token = auth.load_token()
    nc = client.NotionClient(token)
    helper_formulas.patch(nc, {
        "<db_id>": {
            "Is Overdue": 'prop("Status") != "Paid" and prop("Date") < now()',
        },
    })
"""

from .client import NotionClient


def patch(client: NotionClient, formulas_by_db: dict[str, dict[str, str]]) -> dict[str, int]:
    """Add formula properties to each DB.

    Args:
        client: authenticated NotionClient
        formulas_by_db: {db_id: {formula_name: expression}}

    Returns:
        {"added": N, "failed": M}
    """
    added = failed = 0

    for db_id, formulas in formulas_by_db.items():
        print(f"\nDB {db_id}")
        payload = {"properties": {
            name: {"formula": {"expression": expr}}
            for name, expr in formulas.items()
        }}
        try:
            resp = client.update_database(db_id, properties=payload["properties"])
            live = resp.get("properties", {})
            for name in formulas:
                if name in live:
                    expr = live[name].get("formula", {}).get("expression", "")
                    short = (expr[:70] + "...") if len(expr) > 70 else expr
                    print(f"  ✓ {name}")
                    print(f"      {short}")
                    added += 1
                else:
                    print(f"  ✗ {name} — not in response")
                    failed += 1
        except Exception as e:
            print(f"  ERROR: {e}")
            failed += len(formulas)

    print(f"\nDone. Added {added}, failed {failed}.")
    return {"added": added, "failed": failed}


def patch_one(client: NotionClient, db_id: str, formulas: dict[str, str]) -> dict:
    """Single-DB convenience wrapper."""
    return patch(client, {db_id: formulas})
