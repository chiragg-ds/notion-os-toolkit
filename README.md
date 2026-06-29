# notion-os-toolkit

Provider-agnostic Python library for building opinionated Notion workspaces.

Built by [chiragg-ds](https://github.com/chiragg-ds). Powers the [interior-design-os](https://github.com/chiragg-ds/interior-design-os) template and any future vertical OS.

## What it does

| Module | Purpose |
|---|---|
| `auth` | Resolve Notion API token from env var, `.env` file, or `.vscode/mcp.json` |
| `client` | REST wrapper (stdlib only) with rate-limit retry + pagination |
| `provisioner` | Create section pages + databases from a YAML spec (idempotent) |
| `schema_dump` | Generate live `SCHEMA-REFERENCE.md` from any workspace |
| `seeder` | Bulk row creation w/ relation rewiring via template groups |
| `helper_formulas` | Patch checkbox helper formulas onto DBs (handles cross-formula-ref limit) |
| `cockpit_builder` | Assemble operations dashboard pages from a layout spec |
| `blocks` | Block builder helpers (callout, h2, columns, toggle, etc.) |

## Why

Building a Notion OS by hand involves 200+ API calls per workspace, all of which need to be:
- Idempotent (safe to re-run during dev)
- Rate-limit aware
- Schema-aware (Notion has gotchas like the formula-cross-reference limit)

This toolkit handles all of that.

## Install

```bash
pip install notion-os-toolkit
# OR add as a dependency in your repo
```

Requires Python 3.10+ and `pyyaml` (for `provision_from_yaml`).

## Quickstart

```python
from notion_os_toolkit import auth, client, provisioner, schema_dump

nc = client.NotionClient(auth.load_token())

# 1. Provision DBs from a spec
ids = provisioner.provision_from_yaml(nc, "db-spec.yaml", out_path="ids.json")

# 2. Dump live schema for reference
from pathlib import Path
schema_dump.dump(nc, ids["databases"], out_dir=Path("./"), brand_name="My Studio")
```

## License

MIT — see [LICENSE](LICENSE).
