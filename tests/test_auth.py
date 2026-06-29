"""Tests for auth.load_token — env var resolution + file fallback."""
import os
from pathlib import Path

import pytest

from notion_os_toolkit.auth import load_token


def test_loads_from_env_var(monkeypatch):
    monkeypatch.setenv("NOTION_API_KEY", "ntn_from_env_123")
    assert load_token() == "ntn_from_env_123"


def test_alias_env_var(monkeypatch):
    monkeypatch.delenv("NOTION_API_KEY", raising=False)
    monkeypatch.setenv("NOTION_API_TOKEN", "ntn_from_alias_456")
    assert load_token() == "ntn_from_alias_456"


def test_loads_from_env_file(monkeypatch, tmp_path):
    monkeypatch.delenv("NOTION_API_KEY", raising=False)
    monkeypatch.delenv("NOTION_API_TOKEN", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("NOTION_API_KEY=ntn_from_file_789\n")
    assert load_token(env_file=env_file) == "ntn_from_file_789"


def test_raises_when_no_source(monkeypatch, tmp_path):
    monkeypatch.delenv("NOTION_API_KEY", raising=False)
    monkeypatch.delenv("NOTION_API_TOKEN", raising=False)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(RuntimeError, match="No Notion API token"):
        load_token()
