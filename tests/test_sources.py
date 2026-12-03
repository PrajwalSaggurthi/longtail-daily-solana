import json
import re

from brief.sources import Sources


def test_ids_sequential_and_lookup():
    s = Sources()
    assert s.add("coingecko", "u", {"a": 1}, "t") == "S1"
    assert s.add("solana-rpc", "m", None, "t", "HTTP 500") == "S2"
    assert s.get("S2").status == "HTTP 500" and s.get("S1").params == {"a": 1}


def test_every_link_resolves_to_a_source_row(edition):
    html = (edition / "index.html").read_text()
    links = set(re.findall(r'href="#(S\d+)"', html))
    rows = set(re.findall(r'<tr id="(S\d+)"', html))
    assert links and links <= rows


def test_every_number_in_cards_is_linked(edition):
    html = (edition / "index.html").read_text()
    for dd in re.findall(r"<dd>(.*?)</dd>", html):
        assert "<a " in dd or dd == "n/a"


def test_sources_have_endpoint_params_fetched_at(edition):
    d = json.loads((edition / "data.json").read_text())
    assert d["sources"]
    for s in d["sources"]:
        assert s["endpoint"] and s["fetched_at"].endswith("Z") and "params" in s
    refs = {x for v in d["sections"].values() for e in v for x in e["sources"].values() if x}
    assert refs <= {s["id"] for s in d["sources"]}
    kinds = {s["kind"] for s in d["sources"]}
    assert kinds == {"fixture"}


def test_failed_fetch_is_recorded(edition):
    d = json.loads((edition / "data.json").read_text())
    assert any(s["status"].startswith("RPC error") for s in d["sources"])
