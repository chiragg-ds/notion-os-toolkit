"""Tests for block helpers — verify Notion API block shape."""

from notion_os_toolkit.blocks import callout, columns, divider, h2, paragraph, toggle


def test_paragraph_shape():
    b = paragraph("hello")
    assert b["type"] == "paragraph"
    assert b["paragraph"]["rich_text"][0]["text"]["content"] == "hello"


def test_h2_returns_heading_2():
    b = h2("title")
    assert b["type"] == "heading_2"
    assert b["heading_2"]["color"] == "default"


def test_callout_default_emoji():
    b = callout("note")
    assert b["type"] == "callout"
    assert b["callout"]["icon"]["emoji"] == "💡"


def test_divider_no_content():
    b = divider()
    assert b == {"object": "block", "type": "divider", "divider": {}}


def test_toggle_with_children():
    inner = paragraph("inside")
    t = toggle("expand me", children=[inner])
    assert t["type"] == "toggle"
    assert t["toggle"]["children"][0]["type"] == "paragraph"


def test_columns_wraps_each_list():
    col_a = [paragraph("a")]
    col_b = [paragraph("b")]
    c = columns(col_a, col_b)
    assert c["type"] == "column_list"
    assert len(c["column_list"]["children"]) == 2
    assert c["column_list"]["children"][0]["type"] == "column"
