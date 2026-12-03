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


def test_one_card_per_token_with_pool_count(edition):
    d = json.loads((edition / "data.json").read_text())
    for v in d["sections"].values():
        mints = [e["mint"] for e in v]
        assert len(mints) == len(set(mints))
    rugz = d["sections"]["movers"][0]
    assert rugz["name"] == "RUGZ / SOL" and rugz["pools"] == 2 and rugz["liquidity_usd"] == 80000
    assert "2 pools" in (edition / "index.html").read_text()


def test_all_shown_tokens_are_checked_even_with_small_limit(tmp_path):
    from brief.build import build
    from brief.offline import FixtureCG, FixtureRpc
    from conftest import FIX, NOW
    out = build("2026-12-02", 1, FixtureCG(FIX), FixtureRpc(FIX), NOW, tmp_path)
    d = json.loads((out / "data.json").read_text())
    shown = [e for v in d["sections"].values() for e in v]
    assert shown and all(e["sources"]["token"] and e["sources"]["rpc"] for e in shown)
    assert "not run for this token" not in (out / "index.html").read_text()


def test_mints_shortened_with_full_mint_in_title_and_appendix(edition):
    html = (edition / "index.html").read_text()
    d = json.loads((edition / "data.json").read_text())
    m = d["sections"]["movers"][0]["mint"]
    assert f'<code title="{m}">{m[:4]}…{m[-4:]}</code>' in html
    assert f"<td><code>{m}</code></td>" in html
    assert 'rel="icon"' in html


def test_copycats_subsection_and_links(edition):
    html = (edition / "index.html").read_text()
    md = (edition / "brief.md").read_text()
    assert 'id="copycats"' in html and "### Copycats" in md
    r = md.index("## New and risky")
    assert r < md.index("### Copycats") < md.index("### ", md.index("### Copycats") + 5) < md.index("## Healthiest")
    assert "copycat name: 2 tokens use symbol NOVA" in md and "possible copycat" in md and "likely original" in md
    assert re.search(r"7xKX…gAsU \[S\d+\]", md)
    assert re.search(r'href="#S\d+"[^>]*>7xKX…gAsU</a>', html)
    d = json.loads((edition / "data.json").read_text())
    flagged = [e["name"] for v in d["sections"].values() for e in v if any(f["code"] == "copycat_name" for f in e["flags"])]
    assert "nova / SOL" in flagged
