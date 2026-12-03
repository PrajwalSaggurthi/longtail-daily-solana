"""HTML (Jinja2, autoescaped) and Markdown renderers. Every number links to a source id."""
from __future__ import annotations

import re
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup, escape

from .analyze import Entry, Thresholds, age_hours, short_mint
from .sources import Sources

SECTIONS = (
    ("movers", "Movers", "Biggest 24h price moves among pools with at least the liquidity floor."),
    ("risky", "New and risky", "Pools from the new-pools list that trip at least one red flag. A flag is a reason to look closer, not a verdict."),
    ("healthy", "Healthiest long-tail", "Tokens with on-chain authority facts fetched and no red flag raised. This is the absence of known flags, not a safety guarantee."),
)
EMPTY = "Nothing met the rules in this edition."


def fmt_usd(v: float) -> str:
    return f"${v:,.0f}"


def fmt_price(v: float) -> str:
    return "$" + (f"{v:,.2f}" if v >= 1 else f"{v:.8f}".rstrip("0"))


def fmt_pct(v: float) -> str:
    return f"{v:+,.1f}%"


def _link(text: str, sid: str | None) -> Markup:
    if not sid:
        return Markup(escape(text))
    return Markup('<a class="src" href="#{0}" aria-label="{1}, source {0}">{1}</a>').format(sid, text)


def fact(v: float | None, fmt, sid: str | None) -> Markup:
    return Markup("n/a") if v is None else _link(fmt(v), sid)


def age_text(e: Entry, now) -> str:
    a = age_hours(e.created_at, now)
    return "n/a" if a is None else (f"{a:.0f}h" if a < 72 else f"{a / 24:.0f}d")


def flag_html(e: Entry, code: str, text: str) -> Markup:
    """Flag text; copycat flags link each listed mint to its Sources entry."""
    if code != "copycat_name":
        return Markup(escape(text))
    out = Markup(escape(text))
    for m, sid in e.copycat_group:
        sm = short_mint(m)
        out = out.replace(sm, _link(sm, sid), 1) if sid else out
    return out


def flag_md(e: Entry, code: str, text: str) -> str:
    if code == "copycat_name":
        for m, sid in e.copycat_group:
            text = text.replace(short_mint(m), f"{short_mint(m)} [{sid}]", 1)
    return text


def copycats(sections: dict[str, list[Entry]]) -> list[Entry]:
    """Shown entries that carry a copycat flag (for the Copycats subsection)."""
    seen = {e.mint: e for v in sections.values() for e in v if any(c == "copycat_name" for c, _ in e.flags)}
    return list(seen.values())


def md_text(s: str) -> str:
    """Neutralise untrusted text for Markdown tables/headings."""
    return re.sub(r"[`|\[\]<>*_#\\\r\n]", " ", s).strip()[:80]


def entry_json(e: Entry, now) -> dict:
    return {
        "mint": e.mint, "name": e.name, "pool": e.pool, "pools": e.pools, "lists": sorted(e.origin),
        "liquidity_usd": e.liquidity, "volume24_usd": e.volume24, "change24_pct": e.change24,
        "price_usd": e.price, "fdv_usd": e.fdv, "token_reserve_usd": e.token_reserve,
        "pool_created_at": e.created_at, "pool_age_hours": age_hours(e.created_at, now),
        "mint_authority": e.rpc.mint_authority if e.rpc else "unchecked",
        "freeze_authority": e.rpc.freeze_authority if e.rpc else "unchecked",
        "token_2022": e.rpc.token_2022 if e.rpc else None,
        "extensions": e.rpc.extensions if e.rpc else None, "rpc_error": e.rpc_error,
        "flags": [{"code": c, "text": t} for c, t in e.flags],
        "sources": {"pool": e.pool_src, "token": e.token_src, "rpc": e.rpc_src},
    }


def ctx(date: str, sections: dict[str, list[Entry]], th: Thresholds, src: Sources, now, banner: str, checked: int) -> dict:
    mints = list({e.mint: e for v in sections.values() for e in v}.values())
    return {"date": date, "mints": mints, "sections": [(k, t, d, sections[k]) for k, t, d in SECTIONS], "th": th,
            "sources": src.items, "now": now, "banner": banner, "checked": checked,
            "copycats": copycats(sections), "fmt_usd": fmt_usd, "fmt_price": fmt_price, "fmt_pct": fmt_pct}


def render_html(c: dict) -> str:
    env = Environment(loader=FileSystemLoader(Path(__file__).parent / "templates"),
                      autoescape=select_autoescape(["html", "j2"], default=True))
    env.globals.update(fact=fact, flag_html=flag_html, short_mint=short_mint, age_text=age_text, empty=EMPTY)
    return env.get_template("index.html.j2").render(**c)


def render_md(c: dict) -> str:
    th, now = c["th"], c["now"]
    L = [f"# Long Tail Daily - {c['date']}", ""]
    if c["banner"]:
        L += [f"> {c['banner']}", ""]
    L += ["Small-cap Solana tokens, from CoinGecko on-chain data and Solana RPC. "
          "Numbers carry a source id like [S3]; see Sources at the bottom.", ""]
    for key, title, desc, entries in c["sections"]:
        L += [f"## {title}", "", desc, ""]
        if key == "risky" and c["copycats"]:
            L += ["### Copycats", "", "Different tokens in this edition sharing a symbol or name. A signal that a name may be borrowed, "
                  "not proof: tickers are reused legitimately.", ""]
            L += [f"- {md_text(e.name)} (`{e.mint}`): {flag_md(e, 'copycat_name', dict(e.flags)['copycat_name'])}" for e in c["copycats"]]
            L.append("")
        if not entries:
            L += [EMPTY, ""]
        for e in entries:
            L.append(f"### {md_text(e.name)}")
            L.append(f"- Mint: `{e.mint}`" + (f" ({e.pools} pools, deepest shown)" if e.pools > 1 else ""))
            for label, v, f, s in (("Liquidity", e.liquidity, fmt_usd, e.pool_src), ("24h volume", e.volume24, fmt_usd, e.pool_src),
                                   ("24h change", e.change24, fmt_pct, e.pool_src), ("Price", e.price, fmt_price, e.token_src or e.pool_src),
                                   ("FDV", e.fdv, fmt_usd, e.token_src or e.pool_src)):
                L.append(f"- {label}: {'n/a' if v is None else f(v)}" + (f" [{s}]" if v is not None else ""))
            L.append(f"- Pool age: {age_text(e, now)} [{e.pool_src}]")
            if e.rpc:
                L.append(f"- Mint authority: {'LIVE' if e.rpc.mint_authority else 'none'}; freeze authority: "
                         f"{'SET' if e.rpc.freeze_authority else 'none'}; Token-2022: {'yes' if e.rpc.token_2022 else 'no'}"
                         + (f" ({md_text(', '.join(e.rpc.extensions))})" if e.rpc.extensions else "") + f" [{e.rpc_src}]")
            else:
                L.append(f"- On-chain authority checks: not available ({md_text(e.rpc_error or 'not run')})"
                         + (f" [{e.rpc_src}]" if e.rpc_src else ""))
            for c_, t in e.flags:
                L.append(f"- FLAG: {flag_md(e, c_, t)}")
            L.append("")
    L += ["## Method", "",
          f"- Liquidity floor for Movers and the thin-liquidity flag: ${th.liquidity_floor:,.0f}. Below it, percentage moves are mostly noise.",
          f"- Wash-like: 24h volume at least {th.wash_ratio:g}x pool liquidity. Real turnover that high is rare; it is a common wash-trading pattern.",
          f"- Very young: pool under {th.young_hours:g}h old. Little history, easy to misread.",
          "- Mint authority live / freeze authority set: the issuer can still mint or freeze. Read from the mint account via Solana RPC.",
          "- Token-2022 extensions permanentDelegate, transferHook, transferFeeConfig: can move or tax holder funds.",
          f"- Candidates: trending and new pools are merged per mint; {c['checked']} of them got token and RPC lookups, including every token shown above. Others are not shown.",
          "- Copycat name: two or more different base-token mints in the edition share a symbol or a token name (case-insensitive, "
          f"trimmed). Only base tokens are compared, so SOL or USDC as a quote token never matches. If one has at least {th.original_liq_ratio:g}x the "
          "liquidity of the next and the oldest pool it is labelled likely original and the rest possible copycat. This is a signal, not an accusation.",
          "- Healthiest: on-chain facts fetched and zero flags. Ranked by liquidity.", "", "## Sources", "",
          "| id | kind | endpoint | params | fetched_at | status |", "|---|---|---|---|---|---|"]
    for s in c["sources"]:
        p = ", ".join(f"{k}={v}" for k, v in s.params.items()) or "-"
        L.append(f"| {s.id} | {s.kind} | {md_text(s.endpoint)} | {md_text(p)} | {s.fetched_at} | {md_text(s.status)} |")
    L += ["", "---", "", "Information only, not financial advice. Nothing here is a recommendation to buy, sell or hold. "
          "Data may be wrong or stale; do your own research."]
    return "\n".join(L) + "\n"
