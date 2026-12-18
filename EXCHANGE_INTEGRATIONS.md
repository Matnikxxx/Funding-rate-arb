# Exchange integrations

All adapters are **public, read-only** market-data clients
(`fundarb/exchanges/`). There is no API-key handling, no signing and no
private or order endpoint anywhere in the code base; `tests/test_safety_platform.py`
fails the build if such patterns appear.

## Coverage

| Venue | Contracts | Live funding | History | Mark / index | Books | Spot | OI / volume | WebSocket |
|---|---|---|---|---|---|---|---|---|
| Binance | ✓ (static fallback when geo-blocked) | ✓ | ✓ + `data.binance.vision` archive | ✓ | ✓ | ✓ | ✓ | ✓ markPrice stream |
| Bybit | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ tickers (delta cache) |
| OKX | ✓ linear + inverse | ✓ | ✓ (~3 months) | ✓ | ✓ | ✓ | ✓ | ✓ funding-rate channel |
| Hyperliquid | ✓ | ✓ | ✓ funding; last 5000 candles | oracle + mark | ✓ | – | ✓ | ✓ activeAssetCtx |
| Gate.io | ✓ | ✓ | ✓ (180 days) | ✓ | ✓ | ✓ | ✓ | – (REST polling) |
| Bitget | ✓ | ✓ | ✓ (~90 days) | ✓ | ✓ | ✓ | ✓ | – |
| KuCoin | ✓ USDTM | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – |
| Kraken | ✓ PF_ | ✓ | ✓ | ✓ | ✓ | – | ✓ | – |

## Live connectivity result (2026-12-18, this build environment)

From `python -m fundarb connectivity` (`results/connectivity.json`, real
requests, not mocked; final run 2026-12-18 ~19:12 UTC):

| Venue | Result | Notes |
|---|---|---|
| OKX | **ok** | 571 contracts, all REST steps ok; WS reset on port 8443 in the first run → switched to port 443; final run: WS connected, 2 messages in 10 s |
| Hyperliquid | **ok** | 235 contracts; WS connected, 11 messages / 10 snapshots in 10 s |
| Gate.io | **ok** | 1036 contracts |
| Bitget | **ok** | 922 contracts |
| KuCoin | **ok** | 725 contracts |
| Kraken | **ok** | 195 contracts |
| Binance | **partial**: REST `geo_blocked` (HTTP 451) for snapshots and books | contracts from static fallback (labelled `source: reconstructed_static`); history from `data.binance.vision`; WS handshake connected but 0 messages in 10 s |
| Bybit | failed: `geo_blocked` (HTTP 403 CloudFront) | no data |

GitHub-hosted runners are US-based; expect Binance and Bybit to be blocked
there as well. Their adapters are tested offline with fixtures.

## Monitoring

`Http` records call counts, error categories (`network`, `rate_limit`,
`geo_blocked`, `http`, `http_5xx`, `parse`) and latency p50/max; retries with
exponential backoff on network, 429/418 and 5xx. `connectivity` adds data age
(freshness), and `ws.monitor` reports connect time, message count and the
largest gap between messages. Contract changes are appended to
`data/specs/<venue>.json` change logs on every collection.

## Quirks handled

* Bybit `fundingInterval` in minutes; Gate `funding_interval` in seconds;
  KuCoin granularity in ms and next-funding as a countdown.
* Gate cap is `funding_rate_limit`; `funding_cap_ratio` is a ratio (bug found
  with live data and fixed).
* Kraken publishes an absolute funding rate (USD per contract per hour);
  relative = `fundingRate / markPrice`.
* KuCoin and Kraken use `XBT` for BTC.
* Hyperliquid candles: only the most recent 5000; an empty window (start ≥
  end) returns HTTP 500 — pagination stops before that.
* Gate funding history rejects `from` older than 180 days.
