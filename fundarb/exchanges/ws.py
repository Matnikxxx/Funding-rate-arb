"""Public WebSocket funding/mark monitors (read-only). Each protocol = (url, subscribe messages, parser).
Parsers are pure and unit-tested; `monitor()` streams for a bounded time and reports freshness/gaps."""
from __future__ import annotations

import asyncio
import json
import time

from ..models import FundingSnapshot, EXCHANGE, RECONSTRUCTED, now_ms
from .base import f
from .. import mechanics


def binance_sub(natives):
    return "wss://fstream.binance.com/stream?streams=" + "/".join(f"{n.lower()}@markPrice@1s" for n in natives), []


def parse_binance(msg, specs):
    d = msg.get("data", msg)
    if d.get("e") != "markPriceUpdate":
        return []
    sp = specs.get(d["s"])
    if not sp:
        return []
    return [FundingSnapshot("binance", d["s"], sp.asset, sp.quote, int(d["E"]), f(d.get("r")), "predicted", sp.funding_interval_h,
                            int(d["T"]) if d.get("T") else None, EXCHANGE, None, f(d.get("p")), f(d.get("i")))]


def bybit_sub(natives):
    return "wss://stream.bybit.com/v5/public/linear", [{"op": "subscribe", "args": [f"tickers.{n}" for n in natives]}]


def parse_bybit(msg, specs, cache={}):
    if not str(msg.get("topic", "")).startswith("tickers."):
        return []
    d = msg["data"]
    s = d.get("symbol")
    sp = specs.get(s)
    if not sp:
        return []
    st = cache.setdefault(s, {})
    st.update({k: v for k, v in d.items() if v not in (None, "")})      # bybit sends snapshot then deltas
    return [FundingSnapshot("bybit", s, sp.asset, sp.quote, int(msg.get("ts") or 0), f(st.get("fundingRate")), "predicted",
                            sp.funding_interval_h, int(st["nextFundingTime"]) if st.get("nextFundingTime") else None, EXCHANGE, None,
                            f(st.get("markPrice")), f(st.get("indexPrice")), None, f(st.get("bid1Price")), f(st.get("ask1Price")))]


def okx_sub(natives):
    return "wss://ws.okx.com:8443/ws/v5/public", [{"op": "subscribe", "args": [{"channel": "funding-rate", "instId": n} for n in natives]}]


def parse_okx(msg, specs):
    if (msg.get("arg") or {}).get("channel") != "funding-rate" or "data" not in msg:
        return []
    out = []
    for d in msg["data"]:
        sp = specs.get(d["instId"])
        if sp:
            ft = int(d["fundingTime"])
            nft = int(d["nextFundingTime"]) if d.get("nextFundingTime") else None
            out.append(FundingSnapshot("okx", d["instId"], sp.asset, sp.quote, int(d.get("ts") or now_ms()), f(d.get("fundingRate")),
                                       "current_period", (nft - ft) / 3.6e6 if nft else sp.funding_interval_h, ft, EXCHANGE))
    return out


def hyperliquid_sub(natives):
    return "wss://api.hyperliquid.xyz/ws", [{"method": "subscribe", "subscription": {"type": "activeAssetCtx", "coin": n}} for n in natives]


def parse_hyperliquid(msg, specs):
    if msg.get("channel") != "activeAssetCtx":
        return []
    d = msg["data"]
    coin, c = d["coin"], d["ctx"]
    sp = specs.get(coin)
    if not sp:
        return []
    ts = now_ms()
    return [FundingSnapshot("hyperliquid", coin, sp.asset, "USDC", ts, f(c.get("funding")), "predicted", 1.0,
                            mechanics.next_settlement(ts, 1.0), RECONSTRUCTED, None, f(c.get("markPx")), None, f(c.get("oraclePx")))]


PROTOCOLS = {"binance": (binance_sub, parse_binance), "bybit": (bybit_sub, parse_bybit),
             "okx": (okx_sub, parse_okx), "hyperliquid": (hyperliquid_sub, parse_hyperliquid)}


async def _run(exchange, specs, seconds, on_snapshot):
    import websockets
    sub, parse = PROTOCOLS[exchange]
    url, msgs = sub(list(specs))
    stats = {"exchange": exchange, "connected": False, "messages": 0, "snapshots": 0, "max_gap_s": 0.0, "error": None,
             "connect_ms": None}
    t0 = time.perf_counter()
    last = None
    try:
        async with websockets.connect(url, open_timeout=15, ping_interval=20) as ws:
            stats["connected"], stats["connect_ms"] = True, (time.perf_counter() - t0) * 1000
            for m in msgs:
                await ws.send(json.dumps(m))
            end = time.monotonic() + seconds
            while time.monotonic() < end:
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=max(0.1, end - time.monotonic()))
                except asyncio.TimeoutError:
                    break
                stats["messages"] += 1
                now = time.monotonic()
                if last is not None:
                    stats["max_gap_s"] = max(stats["max_gap_s"], now - last)
                last = now
                try:
                    snaps = parse(json.loads(raw), specs)
                except (ValueError, KeyError) as ex:
                    stats["error"] = f"parse: {ex}"
                    continue
                stats["snapshots"] += len(snaps)
                for s in snaps:
                    on_snapshot(s)
    except Exception as ex:          # connectivity result is reported, never fabricated
        stats["error"] = f"{type(ex).__name__}: {str(ex)[:160]}"
    return stats


def monitor(exchange, specs: dict, seconds=10, on_snapshot=lambda s: None) -> dict:
    return asyncio.run(_run(exchange, specs, seconds, on_snapshot))
