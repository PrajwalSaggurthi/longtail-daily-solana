# Long Tail Daily: 2:45 demo script

Track: Analytics, Data & Media. Total runtime 2:45 (limit 3:00). All outputs below come from a real run on 2026-12-03.
**Numbers will differ at recording time** (prices, liquidity, pool age and even which tokens are trending move by the hour). Read what is on screen, not this page. If the copycat pair or the risky card below has dropped off, pick the nearest equivalent on screen and say what the screen says.

What the 2026-12-03 live edition (`python -m brief build --cache`, 15 tokens looked up) contained:
- Copycats box: PQC (two different mints sharing the symbol PQC: `7K52…cxLh` and `kQ7v…9CBD`) and q/acc (`3CZz…FQh1` and `7fMB…AUqY`). Also a six-token QI group.
- New and risky card: q/acc / QTC (`7fMBY42DuiXET9vk3VzVK5d6s57kL2Z8S9xmbt4qAUqY`): liquidity $1,933, pool 2h old, Token-2022 `transferFeeConfig`, copycat flag.
- Numbers to click: PQC (`kQ7v…`) 24h volume $2,458,411 and liquidity $44,174, both source S1 (CoinGecko trending_pools); its price $0.00030584 source S25; its authority line source S26 (Solana RPC getAccountInfo).

**Heads-up on content.** The QI group in the Copycats box includes three tokens whose on-chain name is a vulgar phrase. Do not scroll that part into frame: keep the PQC and q/acc rows in view, or rebuild later when that group is gone. Do not edit or hide numbers in post.

## Setup before you hit record (not on camera)

```bash
cd ~/bounties/longtail-brief
export $(grep -E '^(COINGECKO_API_KEY|COINGECKO_API_PLAN|SOLANA_RPC_URL)=' ~/.env | xargs)   # OFF camera, then clear
unset HISTFILE
python -m brief build --cache     # warm run so the on-camera run is quick and the numbers are known
clear
```
The on-camera run reuses the cache (`.cache/`), so it finishes in seconds. If you want a fully fresh build on camera, delete `.cache/` first and expect about a minute (about 22 to 42 API calls). Never run `env`, `cat ~/.env` or `history` on camera.

## Shot list

| Time | On screen | Say |
|---|---|---|
| 0:00-0:20 | README top (title and "Why"), or a title card: "Long Tail Daily". | "Small Solana tokens are where most rugs and fake volume live, and a price screen does not show that. A token can be up a thousand percent on volume that is fifty times its liquidity, with a brand-new pool and a copied name. Long Tail Daily is a one-page daily brief that puts those facts next to the movers, and every number links to where it came from." |
| 0:20-0:50 | Terminal, large font. Type and run: `python -m brief build --cache`. Output ends with `wrote out/<date>/index.html, brief.md, data.json`. | "One command builds today's edition. It reads CoinGecko's on-chain trending and new pools for Solana, looks up the top tokens, and asks Solana RPC for each token's mint and freeze authority. It writes one HTML page, plus Markdown and JSON." |
| 0:50-1:10 | Run `open out/$(date -u +%F)/index.html`. Browser at full desktop width, top of page. Slowly scroll Movers. | "Here is today's edition on desktop. Movers are the biggest 24 hour price moves, but only among pools with at least twenty-five thousand dollars of liquidity, because below that a percentage move is mostly noise." |
| 1:10-1:25 | Resize the window narrow (or Cmd+Option+I, device toolbar, 390 px wide). Scroll a card. | "Same page on a phone. One column, readable cards, no horizontal scrolling. It is plain HTML, so you can mail it or host it anywhere." |
| 1:25-2:00 | Back to desktop. Click the underlined 24h volume on a mover (2026-12-03: PQC `kQ7v…`, $2,458,411, source S1). The page jumps to the Sources row and highlights it. Go back, click the price (S25), then the authority source (S26). | "Now the receipts. I click this volume figure and it jumps to source S1: the CoinGecko on-chain trending pools endpoint, the parameters, and the exact time it was fetched. This price links to a different call, the token endpoint. And this mint authority line links to a Solana RPC getAccountInfo call on that mint. Nothing on this page is a number I cannot trace." |
| 2:00-2:20 | Scroll to New and risky, then to the Copycats box. Point at the PQC pair (or q/acc): two mints, same symbol. Click one short mint in the box to jump to its source. | "This is the Copycats box. Two different tokens in this edition both call themselves PQC. That is a signal, not an accusation, because tickers get reused legitimately. If one token has five times the liquidity and the oldest pool it is marked likely original and the other a possible copycat. Here neither qualifies, so it just says they share a name." |
| 2:20-2:30 | The q/acc / QTC card (2026-12-03: $1,933 liquidity, pool 2h old, Token-2022 transferFeeConfig). Point at the flags. | "A new and risky card: pool two hours old, under two thousand dollars of liquidity, and a Token-2022 transfer fee extension, which can tax holders. Every flag says why, in plain words. It is a reason to look closer, not a verdict." |
| 2:30-2:45 | Click "Method" in the nav, show the thresholds list, then scroll to the disclaimer. Close on the repo URL: https://github.com/PrajwalSaggurthi/longtail-daily-solana | "The Method section lists every rule and threshold, so you can disagree with them. It is information, not advice: no predictions and no buy language. It is open source, runs from one command, and the whole edition is rebuilt every day. Thanks." |

If you run long, trim the phone and Sources steps by a few seconds each.

## Real output to expect (2026-12-03 run)

```
$ python -m brief build --cache
wrote out/2026-12-03/index.html, brief.md, data.json
```
Sections in `brief.md`: Movers (PQC x2, Jellykit, TERMINUS, Warren), New and risky (with the Copycats subsection, then q/acc and the QI group), Healthiest long-tail (STONK, CLAUDIA), Method, Sources (S1 to S32).

Source rows to open (endpoint shown without any key; the Pro plan base URL appears because the env plan is `pro`):
```
S1   coingecko   .../onchain/networks/solana/trending_pools   duration=24h
S25  coingecko   .../onchain/networks/solana/tokens/kQ7v...   (price and FDV)
S26  solana-rpc  getAccountInfo  mint=kQ7v..., encoding=jsonParsed
```
The `fetched_at` time on each row is the build time, not the recording time. If you rebuild, the S-numbers and tokens change.

## Recording checklist

- Cmd+Shift+5, choose "Record Selected Portion" or entire screen, Options: microphone on, save to Desktop. Stop from the menu bar icon.
- Terminal font 18-20 pt, high contrast, about 100 columns. Browser zoom 110-125%.
- Close other apps and tabs; Do Not Disturb on.
- Hide `~/.env`: do not open it, no editor tab for it. Export the env in the setup step, then `clear`.
- Do not run `env`, `printenv`, `echo $COINGECKO_API_KEY` or `history`; `unset HISTFILE` first. Never show the key, the RPC URL (a provider token can be in it) or any dashboard page.
- Rehearse once and time it. Rebuild right before recording so numbers on screen are current. Do not edit numbers in post. Fabricated claims disqualify.
- Keep the cursor still while speaking; zoom into the Sources row after each click.
- After recording: close the browser tab, make sure no background process is left (`jobs`; `pgrep -fl "python -m brief"`).
