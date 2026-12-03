"""Fixture-backed clients so the brief can be built with no network or keys."""
from __future__ import annotations

import json
from pathlib import Path

from .http import Resp

FIXED_AT = "2026-12-02T12:00:00Z"


class FixtureCG:
    kind = "fixture"
    base = "fixture://coingecko/api/v3"

    def __init__(self, root: Path) -> None:
        self.root = Path(root)

    def get(self, path: str, params: dict | None = None) -> Resp:
        name = path.rsplit("/", 1)[-1]
        files = {"trending_pools": "trending.json", "new_pools": "new.json"}
        f = self.root / files[name] if name in files else self.root / "tokens" / f"{name}.json"
        if not f.exists():
            return Resp(False, None, "HTTP 404", FIXED_AT)
        return Resp(True, json.loads(f.read_text()), "", FIXED_AT)


class FixtureRpc:
    kind = "fixture"
    label = "fixture-rpc"

    def __init__(self, root: Path) -> None:
        self.root = Path(root)

    def call(self, method: str, params: list) -> Resp:
        f = self.root / "rpc" / f"{params[0]}.json"
        if not f.exists():
            return Resp(False, None, "RPC error: account not found", FIXED_AT)
        return Resp(True, json.loads(f.read_text()), "", FIXED_AT)
