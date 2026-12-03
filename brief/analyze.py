"""Ranking and red-flag rules. Pure functions over Entry objects; no network."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

TOKEN_2022 = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
# Token-2022 extensions that let an issuer take or tax holder funds.
RISKY_EXTENSIONS = ("permanentDelegate", "transferHook", "transferFeeConfig")


def short_mint(m: str) -> str:
    return f"{m[:4]}\u2026{m[-4:]}" if len(m) > 12 else m


def symbol_of(e: Entry) -> str:
    """Base token symbol: GeckoTerminal pool names read 'BASE / QUOTE'."""
    return e.name.split(" / ", 1)[0]


@dataclass(frozen=True)
class Thresholds:
    liquidity_floor: float = 25_000.0  # USD pool reserve; below this a move is noise
    wash_ratio: float = 20.0           # 24h volume / liquidity at or above this looks wash-like
    young_hours: float = 12.0          # pool younger than this is "very young"
    top_n: int = 5                     # rows per section
    original_liq_ratio: float = 5.0    # "likely original": at least this x the next-deepest same-name pool


@dataclass
class Rpc:
    mint_authority: str | None
    freeze_authority: str | None
    token_2022: bool
    extensions: list[str]


@dataclass
class Entry:
    mint: str
    name: str
    pool: str
    origin: set[str]
    pool_src: str
    liquidity: float | None = None
    volume24: float | None = None
    change24: float | None = None
    created_at: str | None = None
    fdv: float | None = None
    price: float | None = None
    token_reserve: float | None = None
    token_src: str | None = None
    rpc: Rpc | None = None
    rpc_src: str | None = None
    rpc_error: str = ""
    flags: list[tuple[str, str]] = field(default_factory=list)
    pools: int = 1  # distinct pools seen for this base token
    token_name: str | None = None  # token name from the token lookup, when fetched
    # Copycat group this token is in: (mint, pool source id) per member, this entry included.
    copycat_group: list[tuple[str, str]] = field(default_factory=list)


def _parse_time(created_at: str | None) -> datetime | None:
    if not created_at:
        return None
    try:
        t = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _created(e: Entry) -> datetime | None:
    return _parse_time(e.created_at)


def age_hours(created_at: str | None, now: datetime) -> float | None:
    t = _parse_time(created_at)
    return None if t is None else (now - t).total_seconds() / 3600


def flags_for(e: Entry, th: Thresholds, now: datetime) -> list[tuple[str, str]]:
    """Red flags as (code, plain text). Only asserts what the data shows."""
    out: list[tuple[str, str]] = []
    if e.rpc:
        if e.rpc.mint_authority:
            out.append(("mint_authority", "Mint authority is live: more supply can be created."))
        if e.rpc.freeze_authority:
            out.append(("freeze_authority", "Freeze authority is set: holder accounts can be frozen."))
        for x in e.rpc.extensions:
            if x in RISKY_EXTENSIONS:
                out.append(("risky_extension", f"Token-2022 extension {x} is enabled."))
    liq, vol = e.liquidity, e.volume24
    if liq is not None and liq < th.liquidity_floor:
        out.append(("thin_liquidity", f"Pool liquidity is under ${th.liquidity_floor:,.0f}."))
    if vol and (not liq or vol / liq >= th.wash_ratio):
        ratio = "no liquidity" if not liq else f"{vol / liq:,.0f}x liquidity"
        out.append(("wash_like", f"24h volume is {ratio}, which can indicate wash trading."))
    age = age_hours(e.created_at, now)
    if age is not None and age < th.young_hours:
        out.append(("very_young", f"Pool is {age:.0f}h old."))
    return out


def _norm(s: str | None) -> str:
    return (s or "").strip().casefold()


def copycat_flags(entries: list[Entry], th: Thresholds) -> dict[str, list[tuple[str, str]]]:
    """Flags for different base-token mints sharing a symbol or name (case-insensitive, trimmed).

    Entries are base tokens only (one per mint), so SOL/USDC quote tokens are never compared.
    A signal, not proof: tickers are reused legitimately. Returns mint -> flags.
    """
    by_key: dict[tuple[str, str], list[Entry]] = {}
    for e in entries:
        for kind, raw in (("symbol", symbol_of(e)), ("name", e.token_name)):
            k = _norm(raw)
            if k and k != "unknown":
                by_key.setdefault((kind, k), []).append(e)
    out: dict[str, list[tuple[str, str]]] = {}
    done: set[frozenset[str]] = set()
    for (kind, _), grp in by_key.items():
        mints = frozenset(e.mint for e in grp)
        if len(mints) < 2 or mints in done:  # same group found by both symbol and name: report once
            continue
        done.add(mints)
        label = symbol_of(grp[0]) if kind == "symbol" else (grp[0].token_name or "").strip()
        label = re.sub(r"[^\w .$-]", "?", label)[:40]  # untrusted text
        ranked = sorted(grp, key=lambda e: -(e.liquidity or 0))
        second = ranked[1].liquidity or 0
        top = ranked[0]
        older = all(_created(top) and _created(o) and _created(top) < _created(o) for o in ranked[1:])
        original = top if (top.liquidity or 0) > 0 and (top.liquidity or 0) >= th.original_liq_ratio * second and older else None
        members = [(e.mint, e.pool_src) for e in grp]
        listing = ", ".join(short_mint(m) for m, _ in members)
        for e in grp:
            t = f"copycat name: {len(grp)} tokens use {kind} {label} (mints {listing})."
            if original is not None:
                t += (" Signal only, not proof: this one has the most liquidity and the oldest pool of the group, so it is likely original."
                      if e is original else
                      " Signal only, not proof: another token with this " + kind + " has much more liquidity and an older pool, so this one is a possible copycat.")
            out.setdefault(e.mint, []).append(("copycat_name", t))
            e.copycat_group = members
    return out


def annotate(entries: list[Entry], th: Thresholds, now: datetime) -> None:
    cc = copycat_flags(entries, th)
    for e in entries:
        if e.mint not in cc:
            e.copycat_group = []
        e.flags = flags_for(e, th, now) + cc.get(e.mint, [])


def movers(entries: list[Entry], th: Thresholds) -> list[Entry]:
    ok = [e for e in entries if e.change24 is not None and (e.liquidity or 0) >= th.liquidity_floor]
    return sorted(ok, key=lambda e: abs(e.change24), reverse=True)[: th.top_n]


def new_and_risky(entries: list[Entry], th: Thresholds) -> list[Entry]:
    risky = [e for e in entries if "new" in e.origin and e.flags]
    return sorted(risky, key=lambda e: (-len(e.flags), -(e.liquidity or 0)))[: th.top_n]


def healthiest(entries: list[Entry], th: Thresholds) -> list[Entry]:
    """Passes every check, including on-chain authority checks (so rpc must have succeeded)."""
    ok = [e for e in entries if e.rpc is not None and not e.flags]
    return sorted(ok, key=lambda e: -(e.liquidity or 0))[: th.top_n]
