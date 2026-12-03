"""CLI: python -m brief build [--date YYYY-MM-DD] [--limit N] [--out DIR] [--fixtures DIR] [--cache]"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from .build import build
from .http import CoinGecko, Http, SolanaRpc
from .offline import FixtureCG, FixtureRpc

FIXTURE_NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)
SAMPLE_BANNER = "Sample edition built from synthetic fixtures. Tokens, numbers and mints are invented, not live data."


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="brief")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="build one edition")
    b.add_argument("--date", help="edition label, YYYY-MM-DD (default: today UTC)")
    b.add_argument("--limit", type=int, default=10, help="tokens to look up in detail (default 10)")
    b.add_argument("--out", default="out", help="output root (default: out)")
    b.add_argument("--fixtures", help="build offline from a fixtures dir (synthetic sample)")
    b.add_argument("--cache", action="store_true", help="cache HTTP responses in .cache/")
    a = p.parse_args(argv)
    if not 1 <= a.limit <= 25:
        p.error("--limit must be 1..25")
    now = datetime.now(timezone.utc)
    date = a.date or now.strftime("%Y-%m-%d")
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        p.error("--date must be YYYY-MM-DD")
    if a.fixtures:
        cg, rpc, now, banner = FixtureCG(Path(a.fixtures)), FixtureRpc(Path(a.fixtures)), FIXTURE_NOW, SAMPLE_BANNER
    else:
        http = Http(cache_dir=".cache" if a.cache else None)
        cg, rpc, banner = CoinGecko(http), SolanaRpc(http), ""
    try:
        out = build(date, a.limit, cg, rpc, now, Path(a.out), banner=banner)
    except RuntimeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(f"wrote {out}/index.html, brief.md, data.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
