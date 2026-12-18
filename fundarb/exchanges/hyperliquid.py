"""Hyperliquid perps (USDC-margined, on-chain order book). Funding settles EVERY HOUR; the `funding` field in
metaAndAssetCtxs is the current hourly rate (predicted for the next hourly settlement). Funding notional uses the ORACLE
price (size * oraclePx), not mark. Rate is capped at 4%/hour. No mark-price candle endpoint exists: perp bars are
last-trade candles (labelled 'last'). Spot tokens differ from perp names, so spot legs are not offered here."""
from __future__ import annotations

from ..models import Bar, Book, ContractSpec, FundingEvent, FundingSnapshot, RECONSTRUCTED, HOUR_MS
from .base import Exchange, Http, f
from .. import mechanics

BASE = "https://api.hyperliquid.xyz"


class Hyperliquid(Exchange):
    name = "hyperliquid"
    has_spot = False
    perp_fees = {"maker": 0.00015, "taker": 0.00045}
    spot_fees = {}

    def __init__(self, http=None):
        super().__init__(http or Http(BASE, min_interval_s=0.6))
        self._meta = None

    @staticmethod
    def parse_meta(meta_ctx) -> tuple[list[ContractSpec], list[dict]]:
        meta, ctxs = meta_ctx
        specs = []
        for u in meta["universe"]:
            specs.append(ContractSpec("hyperliquid", u["name"], u["name"].upper(), "USDC", "USDC", "linear", 1.0, 1.0, 0.04, -0.04,
                                      "oracle", 10 ** -int(u.get("szDecimals", 0)), None, f(u.get("maxLeverage")), None,
                                      not u.get("isDelisted", False), None))
        return specs, ctxs

    @staticmethod
    def parse_snapshots(specs, ctxs, ts: int) -> list[FundingSnapshot]:
        out = []
        for sp, c in zip(specs, ctxs):
            mark, imp = f(c.get("markPx")), c.get("impactPxs") or [None, None]
            vol = f(c.get("dayNtlVlm"))
            oi = (f(c.get("openInterest")) or 0) * (f(c.get("oraclePx")) or 0)
            out.append(FundingSnapshot("hyperliquid", sp.native, sp.asset, "USDC", ts, f(c.get("funding")), "predicted", 1.0,
                                       mechanics.next_settlement(ts, 1.0), RECONSTRUCTED, None, mark, None, f(c.get("oraclePx")),
                                       f(imp[0]), f(imp[1]), oi or None, vol, 0.04, -0.04))
        return out

    @staticmethod
    def parse_history(rows, native):
        return [FundingEvent("hyperliquid", native, int(r["time"]), float(r["fundingRate"]), 1.0) for r in rows]

    def _info(self, body):
        return self.http.post("/info", json=body)

    def contracts(self):
        if self._meta is None:
            self._meta = self.parse_meta(self._info({"type": "metaAndAssetCtxs"}))[0]
        return self._meta

    def snapshots(self, natives=None):
        from ..models import now_ms
        specs, ctxs = self.parse_meta(self._info({"type": "metaAndAssetCtxs"}))
        self._meta = specs
        snaps = self.parse_snapshots(specs, ctxs, now_ms())
        return [s for s in snaps if natives is None or s.native in natives]

    def funding_history(self, native, start_ms, end_ms):
        out, a = {}, start_ms
        for _ in range(1000):
            rows = self._info({"type": "fundingHistory", "coin": native, "startTime": a, "endTime": end_ms})
            if not rows:
                break
            for e in self.parse_history(rows, native):
                out[e.ts] = e
            last = max(int(r["time"]) for r in rows)
            if last <= a or len(rows) < 500:
                break
            a = last + 1
            if a >= end_ms:
                break
        return sorted(out.values(), key=lambda e: e.ts)

    def perp_bars(self, native, start_ms, end_ms):
        # the API serves only the most recent 5000 candles; asking for older ones returns HTTP 500
        out, a = {}, max(start_ms, end_ms - 4990 * HOUR_MS)
        for _ in range(200):
            rows = self._info({"type": "candleSnapshot", "req": {"coin": native, "interval": "1h", "startTime": a, "endTime": end_ms}})
            if not rows:
                break
            for r in rows:
                out[int(r["t"])] = Bar(int(r["t"]), float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"]), float(r["v"]) * float(r["c"]))
            last = max(int(r["t"]) for r in rows)
            if last <= a or len(rows) < 500:
                break
            a = last + HOUR_MS
            if a >= end_ms:     # an empty window (start >= end) is answered with HTTP 500
                break
        return sorted(out.values(), key=lambda b: b.ts), "last"

    def perp_book(self, native, depth=20, spec=None):
        r = self._info({"type": "l2Book", "coin": native})
        bids, asks = r["levels"]
        return Book("hyperliquid", native, [(float(x["px"]), float(x["sz"])) for x in bids[:depth]],
                    [(float(x["px"]), float(x["sz"])) for x in asks[:depth]], int(r.get("time") or 0))
