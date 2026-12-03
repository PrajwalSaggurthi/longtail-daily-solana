# Submission answers (Superteam Earn form)

Track: Analytics, Data & Media. Paste each answer as written. Word limits are from the form.

## Project name
Long Tail Daily

## One-line pitch (max 120 characters)
A daily one-page brief on small Solana tokens: movers, risky new pools, copycat names, every number sourced.

## What role does Coingecko API play in your project? (max 150 words)
CoinGecko supplies all market data. Endpoints and fields:
- `/onchain/networks/solana/trending_pools` (`duration=24h`) and `/onchain/networks/solana/new_pools`: `reserve_in_usd`, `volume_usd.h24`, `price_change_percentage.h24`, `pool_created_at`, `fdv_usd`, `base_token_price_usd`, pool `name` (base symbol) and base token id.
- `/onchain/networks/solana/tokens/{mint}`: `price_usd`, `fdv_usd`, `total_reserve_in_usd` and token `name`.

They drive Movers, the liquidity floor, the wash-like (volume over liquidity), thin liquidity and very-young flags, and the Copycats box (different mints sharing a symbol or name). Pro plan uses `pro-api.coingecko.com` with `x-cg-pro-api-key`, otherwise the demo URL and header; 429s back off and retry. A build makes about 2 + 2 x N calls (22 for N=10). Every figure in the page links to a Sources row with endpoint, params and `fetched_at`; the key is never written to output or cache.

## How does your project use Solana? (max 120 words)
For each candidate token the brief calls Solana JSON-RPC `getAccountInfo` (`jsonParsed`) on the mint (`SOLANA_RPC_URL`, public mainnet-beta by default). It reads `mintAuthority`, `freezeAuthority`, the owning program (SPL Token or Token-2022) and Token-2022 `extensions`. A live mint authority, a set freeze authority, or the extensions `permanentDelegate`, `transferHook` and `transferFeeConfig` become red flags on the token's card. Solana facts sit next to CoinGecko pool data so a reader can see why a mover should or should not be trusted. Read-only: no signing, no transactions. Limits: it does not check liquidity locks or holder concentration.

## Any feedback on building with Coingecko API? (max 80 words)
- Pro and demo plans differ in both base URL and header name (`x-cg-pro-api-key` vs `x-cg-demo-api-key`); we made the plan a setting.
- A token can appear in several pools, so we deduplicate by mint and keep the deepest pool.
- Token names and symbols are free text, so one name shows up on different mints; that is what our Copycats box surfaces. A verified or original marker on token lookups would help.

## Links
- GitHub: https://github.com/PrajwalSaggurthi/longtail-daily-solana
- Demo video: <video link>
- X handle: <X handle>
