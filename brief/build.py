"""Build one edition: fetch, analyse, write index.html, brief.md, data.json."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from .analyze import Thresholds, annotate, healthiest, movers, new_and_risky
from .fetch import gather, lookup
from .render import ctx, entry_json, render_html, render_md
from .sources import Sources


MAX_LOOKUPS = 20  # 2 calls each + 2 list calls = 42 max


def _rank(entries: list, th: Thresholds, now: datetime) -> dict[str, list]:
    annotate(entries, th, now)
    return {"movers": movers(entries, th), "risky": new_and_risky(entries, th), "healthy": healthiest(entries, th)}


def build(date: str, limit: int, cg: Any, rpc: Any, now: datetime, out_root: Path,
          th: Thresholds = Thresholds(), banner: str = "") -> Path:
    src = Sources()
    entries = gather(cg, rpc, src, limit, now)
    sections = _rank(entries, th, now)
    # Every token shown in any section gets token + RPC lookups (cap: MAX_LOOKUPS distinct tokens).
    # Lookups can change flags and so the ranking; repeat until the shown set is fully checked.
    for _ in range(MAX_LOOKUPS):
        shown = {e.mint: e for v in sections.values() for e in v}
        todo = [e for e in shown.values() if not e.token_src]
        room = MAX_LOOKUPS - sum(1 for e in entries if e.token_src)
        if not todo or room <= 0:
            break
        for e in todo[:room]:
            lookup(cg, rpc, src, e)
        sections = _rank(entries, th, now)
    for v in sections.values():
        for e in v:
            if not e.token_src:
                e.rpc_error = f"lookup cap of {MAX_LOOKUPS} tokens reached"
    checked = sum(1 for e in entries if e.token_src)
    c = ctx(date, sections, th, src, now, banner, checked)
    out = Path(out_root) / date
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(render_html(c), encoding="utf-8")
    (out / "brief.md").write_text(render_md(c), encoding="utf-8")
    data = {"date": date, "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "banner": banner,
            "thresholds": vars(th) if hasattr(th, "__dict__") else {}, "checked_tokens": checked,
            "sections": {k: [entry_json(e, now) for e in v] for k, v in sections.items()},
            "sources": src.to_list()}
    (out / "data.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return out
