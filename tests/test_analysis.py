import json

from brief.analyze import Entry, Rpc, Thresholds, annotate, healthiest, movers, new_and_risky
from brief.fetch import merge_pools, parse_pool, pick_candidates, parse_rpc
from conftest import NOW

TH = Thresholds()


def mk(name, liq=100_000, vol=50_000, chg=1.0, age=100, rpc="clean", origin="trending", mint=None):
    e = Entry(mint or name, name, "p", {origin}, "S1", liq, vol, chg,
              f"2026-12-0{2 - (age // 24)}T{12 - age % 24:02d}:00:00Z" if age < 24 else "2026-11-20T00:00:00Z")
    if age < 12:
        e.created_at = f"2026-12-02T{12 - age:02d}:00:00Z"
    e.rpc = {"clean": Rpc(None, None, False, []), "mint": Rpc("x", None, False, []),
             "freeze": Rpc(None, "y", False, []), "ext": Rpc(None, None, True, ["transferHook"]),
             None: None}[rpc]
    return e


def flags(e):
    annotate([e], TH, NOW)
    return {c for c, _ in e.flags}


def test_clean_has_no_flags():
    assert flags(mk("a")) == set()


def test_authority_flags():
    assert flags(mk("a", rpc="mint")) == {"mint_authority"}
    assert flags(mk("a", rpc="freeze")) == {"freeze_authority"}
    assert flags(mk("a", rpc="ext")) == {"risky_extension"}


def test_wash_ratio_boundary():
    assert "wash_like" not in flags(mk("a", liq=50_000, vol=50_000 * 19.9))
    assert "wash_like" in flags(mk("a", liq=50_000, vol=50_000 * 20))
    assert "wash_like" in flags(mk("a", liq=0, vol=10))


def test_thin_and_young():
    assert "thin_liquidity" in flags(mk("a", liq=24_999))
    assert "very_young" in flags(mk("a", age=2))
    assert "very_young" not in flags(mk("a", age=100))


def test_unchecked_is_not_healthy():
    es = [mk("a", rpc=None), mk("b")]
    annotate(es, TH, NOW)
    assert [e.name for e in healthiest(es, TH)] == ["b"]


def test_movers_ranking_floor_and_abs():
    es = [mk("small", chg=5), mk("down", chg=-80), mk("up", chg=50), mk("thin", liq=1000, chg=999)]
    annotate(es, TH, NOW)
    assert [e.name for e in movers(es, TH)] == ["down", "up", "small"]


def test_movers_top_n():
    es = [mk(f"t{i}", chg=i) for i in range(10)]
    assert len(movers(es, TH)) == TH.top_n


def test_new_and_risky_only_new_with_flags():
    es = [mk("old", rpc="mint"), mk("newok", origin="new"), mk("newbad", origin="new", rpc="mint"),
          mk("newworse", origin="new", rpc="mint", vol=10_000_000)]
    annotate(es, TH, NOW)
    assert [e.name for e in new_and_risky(es, TH)] == ["newworse", "newbad"]


def test_healthiest_sorted_by_liquidity():
    es = [mk("a", liq=30_000), mk("b", liq=90_000), mk("c", liq=60_000, rpc="mint")]
    annotate(es, TH, NOW)
    assert [e.name for e in healthiest(es, TH)] == ["b", "a"]


def test_merge_keeps_deepest_pool_and_both_origins():
    a, b = mk("x", liq=10, mint="M"), mk("x2", liq=99, mint="M", origin="new")
    (m,) = merge_pools([[a], [b]])
    assert m.liquidity == 99 and m.origin == {"trending", "new"}


def test_pick_candidates_alternates():
    es = [mk("t1"), mk("t2"), mk("n1", origin="new"), mk("n2", origin="new")]
    assert [e.name for e in pick_candidates(es, 3)] == ["t1", "n1", "t2"]


def test_parse_pool_rejects_bad_mint():
    item = {"attributes": {"name": "x"}, "relationships": {"base_token": {"data": {"id": "solana_../../etc"}}}}
    assert parse_pool(item, "S1", "new") is None


def test_parse_rpc_token2022():
    res = {"value": {"owner": "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb", "data": {"parsed": {"type": "mint", "info": {
        "mintAuthority": None, "freezeAuthority": "f", "extensions": [{"extension": "permanentDelegate"}]}}}}}
    r = parse_rpc(res)
    assert r.token_2022 and r.freeze_authority == "f" and r.extensions == ["permanentDelegate"]
    assert parse_rpc({"value": None}) is None


def test_merge_counts_pools_per_mint():
    a, b = mk("x", liq=10, mint="M"), mk("x", liq=99, mint="M")
    a.pool, b.pool = "p1", "p2"
    (m,) = merge_pools([[a], [b]])
    assert m.pools == 2 and m.liquidity == 99


def cc(*es):
    annotate(list(es), TH, NOW)
    return {e.mint: [t for c, t in e.flags if c == "copycat_name"] for e in es}


def pair(n1="PQC / SOL", n2="PQC / SOL", l1=500_000, l2=20_000, **kw):
    a = mk(n1, liq=l1, mint="AAAA1111bbbbCCCC", **kw)
    b = mk(n2, liq=l2, mint="DDDD2222eeeeFFFF", **kw)
    a.created_at, b.created_at = "2026-11-01T00:00:00Z", "2026-12-02T00:00:00Z"
    return a, b


def test_copycat_same_symbol_flags_both_with_roles():
    a, b = pair()
    r = cc(a, b)
    assert "2 tokens use symbol PQC (mints AAAA…CCCC, DDDD…FFFF)" in r[a.mint][0]
    assert "likely original" in r[a.mint][0] and "possible copycat" in r[b.mint][0]
    assert "not proof" in r[b.mint][0]


def test_copycat_symbol_case_and_whitespace_insensitive():
    a, b = pair("PQC / SOL", " pqc  / USDC")
    assert all(cc(a, b).values())


def test_copycat_same_token_name_different_case():
    a, b = pair("AAA / SOL", "BBB / SOL")
    a.token_name, b.token_name = "Pay Quick Coin", " pay quick coin "
    r = cc(a, b)
    assert "use name Pay Quick Coin" in r[a.mint][0] and r[b.mint]


def test_copycat_no_roles_when_liquidity_similar():
    a, b = pair(l1=30_000, l2=20_000)
    r = cc(a, b)
    assert r[a.mint] and "original" not in r[a.mint][0] and "copycat" not in r[b.mint][0].split("copycat name")[1]


def test_copycat_not_for_quote_tokens_or_same_mint():
    a, b = mk("AAA / SOL", mint="M1"), mk("BBB / SOL", mint="M2")
    c = mk("CCC / USDC", mint="M3")
    assert not any(cc(a, b, c).values())
    d = mk("PQC / SOL", mint="M4")
    assert not any(cc(d).values())


def test_copycat_parse_pool_uses_base_symbol_only():
    def item(name, mint):
        return {"attributes": {"name": name}, "relationships": {"base_token": {"data": {"id": "solana_" + mint}}}}
    x = parse_pool(item("AAA / SOL", "6jvRxZjKfGmK3WCBJV1HQNcMG3yLEPC1NR6XJZiDGZr1"), "S1", "new")
    y = parse_pool(item("BBB / SOL", "5pZzb6ja5ppXHt5wHGoqEFpiWYwR5XkKr3ghiD5fANHi"), "S1", "new")
    assert not any(cc(x, y).values())


def test_copycat_label_sanitised():
    a, b = pair("<b>x / SOL", "<B>X / SOL")
    assert "<" not in cc(a, b)[a.mint][0]
