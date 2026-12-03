# Long Tail Daily

A static daily market brief for small-cap Solana tokens. One command writes a single readable HTML page (plus Markdown and JSON): what moved, what is new and shaky, and what looks clean.

## Why

Long-tail Solana tokens are where most rugs and wash-traded volume live, and price screens do not show it. This brief puts the on-chain facts (live mint authority, freeze authority, Token-2022 extensions, volume that is absurd for the liquidity) next to the movers, so a reader can see why a number should or should not be trusted. Every number links to a sources appendix entry with the endpoint, params and `fetched_at`. It is information, not advice: no predictions, no "buy" language.

## Try it in 60 seconds

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m brief build --fixtures tests/fixtures --limit 12 --out out --date 2026-12-02
open out/2026-12-02/index.html
```

That uses synthetic fixtures: no network, no keys. A committed example is in `samples/2026-12-02/`. For a live edition set the environment below and run `.venv/bin/python -m brief build [--date YYYY-MM-DD] [--limit N] [--cache]`. Output goes to `out/YYYY-MM-DD/` (`index.html`, `brief.md`, `data.json`). Tests: `.venv/bin/python -m pytest`. Demo script and form answers: `docs/`.

## How we use the CoinGecko API

On-chain (GeckoTerminal-backed) endpoints, Solana network:

- `/onchain/networks/solana/trending_pools` (`duration=24h`) and `/onchain/networks/solana/new_pools`: pool liquidity (`reserve_in_usd`), 24h volume, 24h price change, pool creation time, FDV, base token.
- `/onchain/networks/solana/tokens/{mint}` for the top candidates (default 10, alternating trending and new): price, FDV, total reserve across pools.
- Pro plan (`COINGECKO_API_PLAN=pro`) uses `pro-api.coingecko.com` with `x-cg-pro-api-key`; otherwise `api.coingecko.com` with `x-cg-demo-api-key`. 429s back off and retry. The key is sent as a header only and never written to output or cache.
- `/onchain/pools/megafilter` (Analyst plan) is not used in v1; trending plus new pools covers the sections without a plan requirement.

Endpoint reference: https://docs.coingecko.com/reference/endpoint-overview

A live edition makes about 2 + 2 x N calls (22 for the default N=10).

## How we use Solana

For each candidate token the brief calls `getAccountInfo` (`jsonParsed`) on the mint over JSON-RPC and reads the mint authority, freeze authority, owning program (SPL Token vs Token-2022) and Token-2022 extensions. A live mint or freeze authority, or the extensions `permanentDelegate`, `transferHook` and `transferFeeConfig`, become red flags. The RPC URL is never printed; sources show it as `solana-rpc`.

## Configuration

Environment variable names only (values are never printed or stored):

- `COINGECKO_API_KEY`: CoinGecko key.
- `COINGECKO_API_PLAN`: `pro` for the Pro base URL and header; anything else means demo.
- `SOLANA_RPC_URL`: JSON-RPC endpoint; defaults to the public mainnet-beta endpoint (rate limited).

## Checks

| Flag | Rule | Source |
|---|---|---|
| mint authority | Mint authority is live | Solana RPC |
| freeze authority | Freeze authority is set | Solana RPC |
| risky extension | Token-2022 `permanentDelegate`, `transferHook` or `transferFeeConfig` | Solana RPC |
| thin liquidity | Pool liquidity under $25,000 | CoinGecko pools |
| wash like | 24h volume at least 20x liquidity | CoinGecko pools |
| very young | Pool under 12h old | CoinGecko pools |
| copycat name | Two or more different base-token mints in the edition share a symbol or token name (case-insensitive, trimmed). Quote tokens such as SOL or USDC are never compared. If one has at least 5x the liquidity of the next and the oldest pool it is labelled "likely original" and the rest "possible copycat". A signal, not an accusation: tickers are reused legitimately. | CoinGecko pools and token lookups |

## Limitations

- Heuristics, not verdicts. Thresholds (liquidity floor $25,000, wash-like 20x volume/liquidity, very young under 12h) are in the Method section and in `brief/analyze.py`.
- Every token shown in a section gets token and RPC lookups (cap 20 distinct tokens, at most 42 calls). A card says "not available" only when a lookup failed or the cap was hit, with the reason.
- A pool list from CoinGecko is a snapshot; `--date` is a label, the data is whatever was fetched at run time.
- Authority checks read the mint account only. They do not cover liquidity locks, holder concentration or contract risk.
- If an endpoint is unavailable the failure is recorded in Sources rather than hidden.

## License

MIT, see `LICENSE`.
