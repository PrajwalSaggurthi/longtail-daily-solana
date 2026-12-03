import json
import re

from brief.render import md_text


def test_html_escapes_untrusted_names(edition):
    html = (edition / "index.html").read_text()
    assert "<script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


def test_html_has_no_js_and_footer(edition):
    html = (edition / "index.html").read_text()
    assert "<script" not in html and "Information only, not financial advice" in html
    assert 'lang="en"' in html and "viewport" in html
    low = html.lower()
    assert "buy now" not in low and "price target" not in low


def test_markdown_neutralises_names(edition):
    md = (edition / "brief.md").read_text()
    assert "<script>" not in md
    assert md_text("a|b`c[d]\n<e>") == "a b c d   e"


def test_sections_and_data_json(edition):
    d = json.loads((edition / "data.json").read_text())
    names = {k: [e["name"] for e in v] for k, v in d["sections"].items()}
    assert names["movers"][0] == "RUGZ / SOL"
    assert "THIN / SOL" not in names["movers"]
    assert {"BABY / SOL", "WASH / SOL"} <= set(names["risky"])
    assert "OKAY / SOL" in names["healthy"] and "BABY / SOL" not in names["healthy"]
    assert "GHST / SOL" not in names["healthy"]  # rpc missing -> unverified, never healthy
