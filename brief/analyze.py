"""Ranking and red-flag rules. Pure functions over Entry objects; no network."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

TOKEN_2022 = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
# Token-2022 extensions that let an issuer take or tax holder funds.
RISKY_EXTENSIONS = ("permanentDelegate", "transferHook", "transferFeeConfig")


@dataclass(frozen=True)
class Thresholds:
    liquidity_floor: float = 25_000.0  # USD pool reserve; below this a move is noise
    wash_ratio: float = 20.0           # 24h volume / liquidity at or above this looks wash-like
    young_hours: float = 12.0          # pool younger than this is "very young"
    top_n: int = 5                     # rows per section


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


def age_hours(created_at: str | None, now: datetime) -> float | None:
    if not created_at:
        return None
    try:
        t = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    except ValueError:
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return (now - t).total_seconds() / 3600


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


def annotate(entries: list[Entry], th: Thresholds, now: datetime) -> None:
    for e in entries:
        e.flags = flags_for(e, th, now)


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
