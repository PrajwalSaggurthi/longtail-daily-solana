"""Gather pools, token details and RPC facts into Entry objects, recording sources."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from .analyze import TOKEN_2022, Entry, Rpc
from .sources import Sources

NET = "/onchain/networks/solana"
_B58 = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


def num(v: Any) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _get(d: Any, *path: str) -> Any:
    for p in path:
        if not isinstance(d, dict):
            return None
        d = d.get(p)
    return d


def parse_pool(item: dict, src: str, origin: str) -> Entry | None:
    a = item.get("attributes") or {}
    tid = _get(item, "relationships", "base_token", "data", "id") or ""
    mint = tid.removeprefix("solana_")
    if not _B58.match(mint):  # mint ends up in a URL path, so validate
        return None
    return Entry(
        mint=mint, name=str(a.get("name") or "unknown"), pool=str(a.get("address") or ""),
        origin={origin}, pool_src=src, liquidity=num(a.get("reserve_in_usd")),
        volume24=num(_get(a, "volume_usd", "h24")), change24=num(_get(a, "price_change_percentage", "h24")),
        created_at=a.get("pool_created_at"), fdv=num(a.get("fdv_usd")), price=num(a.get("base_token_price_usd")),
    )


def merge_pools(lists: list[list[Entry]]) -> list[Entry]:
    """One entry per mint: keep the deepest pool, remember every list it appeared in."""
    best: dict[str, Entry] = {}
    seen: dict[str, set[str]] = {}
    for lst in lists:
        for e in lst:
            cur = best.get(e.mint)
            pools = seen.setdefault(e.mint, set())
            pools.add(e.pool)
            if cur is None:
                best[e.mint] = e
                continue
            origin = cur.origin | e.origin
            if (e.liquidity or 0) > (cur.liquidity or 0):
                best[e.mint] = e
            best[e.mint].origin = origin
    for m, e in best.items():
        e.pools = len(seen[m])
    return list(best.values())


def pick_candidates(entries: list[Entry], limit: int) -> list[Entry]:
    """Alternate trending and new so both lists get checked."""
    t = [e for e in entries if "trending" in e.origin]
    n = [e for e in entries if "trending" not in e.origin]
    out: list[Entry] = []
    while (t or n) and len(out) < limit:
        for q in (t, n):
            if q and len(out) < limit:
                out.append(q.pop(0))
    return out


def parse_rpc(result: Any) -> Rpc | None:
    value = (result or {}).get("value") if isinstance(result, dict) else None
    info = _get(value, "data", "parsed", "info")
    if not isinstance(info, dict) or _get(value, "data", "parsed", "type") != "mint":
        return None
    exts = [x.get("extension", "?") for x in info.get("extensions") or [] if isinstance(x, dict)]
    return Rpc(info.get("mintAuthority"), info.get("freezeAuthority"), value.get("owner") == TOKEN_2022, exts)


def gather(cg: Any, rpc: Any, src: Sources, limit: int, now: datetime) -> list[Entry]:
    kind = getattr(cg, "kind", "coingecko")
    lists = []
    for origin, path, params in (("trending", f"{NET}/trending_pools", {"duration": "24h"}),
                                 ("new", f"{NET}/new_pools", {})):
        r = cg.get(path, params or None)
        sid = src.add(kind, cg.base + path, params, r.fetched_at, r.error)
        items = r.body.get("data", []) if r.ok and isinstance(r.body, dict) else []
        lists.append([e for e in (parse_pool(i, sid, origin) for i in items if isinstance(i, dict)) if e])
    entries = merge_pools(lists)
    if not entries:
        raise RuntimeError("CoinGecko returned no pools; see sources for the errors")
    for e in pick_candidates(entries, limit):
        lookup(cg, rpc, src, e)
    return entries


def lookup(cg: Any, rpc: Any, src: Sources, e: Entry) -> None:
    """Token details (CoinGecko) and mint-account facts (Solana RPC) for one entry."""
    kind = getattr(cg, "kind", "coingecko")
    path = f"{NET}/tokens/{e.mint}"
    r = cg.get(path)
    e.token_src = src.add(kind, cg.base + path, {}, r.fetched_at, r.error)
    a = _get(r.body, "data", "attributes") if r.ok else None
    if isinstance(a, dict):
        e.price = num(a.get("price_usd")) if num(a.get("price_usd")) is not None else e.price
        e.token_name = str(a["name"]) if a.get("name") else None
        e.token_reserve = num(a.get("total_reserve_in_usd"))
        e.fdv = num(a.get("fdv_usd")) if num(a.get("fdv_usd")) is not None else e.fdv
    params = {"mint": e.mint, "encoding": "jsonParsed"}
    r = rpc.call("getAccountInfo", [e.mint, {"encoding": "jsonParsed"}])
    e.rpc_src = src.add(getattr(rpc, "kind", "solana-rpc"), f"{rpc.label} getAccountInfo", params,
                        r.fetched_at, r.error)
    e.rpc = parse_rpc(r.body) if r.ok else None
    if r.ok and e.rpc is None:
        e.rpc_error = "account is not a parsed token mint"
    elif not r.ok:
        e.rpc_error = r.error
