"""Sources appendix: every fetch is recorded once; every number cites one entry."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict


@dataclass
class Source:
    id: str
    kind: str  # "coingecko" | "solana-rpc" | "fixture"
    endpoint: str
    params: dict
    fetched_at: str
    status: str  # "ok" or a short error


@dataclass
class Sources:
    items: list[Source] = field(default_factory=list)

    def add(self, kind: str, endpoint: str, params: dict | None, fetched_at: str, error: str = "") -> str:
        sid = f"S{len(self.items) + 1}"
        self.items.append(Source(sid, kind, endpoint, dict(params or {}), fetched_at, error or "ok"))
        return sid

    def get(self, sid: str) -> Source:
        return next(s for s in self.items if s.id == sid)

    def to_list(self) -> list[dict]:
        return [asdict(s) for s in self.items]
