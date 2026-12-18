"""Bitget v2 USDT-FUTURES + spot. tickers.fundingRate is the current-period (predicted) rate. contracts.fundInterval
is in hours. Bitget's ticker endpoint has no next-settlement time, so it is derived from the UTC interval grid and
labelled RECONSTRUCTED."""
from __future__ import annotations

from ..models import Book, ContractSpec, FundingEvent, FundingSnapshot, RECONSTRUCTED, HOUR_MS
from .base import Exchange, Http, f, hourly_bars
from .. import mechanics

BASE = "https://api.bitget.com"
PT = "USDT-FUTURES"


class Bitget(Exchange):
    name = "bitget"
    perp_fees = {"maker": 0.0002, "taker": 0.0006}
    spot_fees = {"maker": 0.001, "taker": 0.001}

    def __init__(self, http=None):
        super().__init__(http or Http(BASE, min_interval_s=0.12))
        self._specs = None

    @staticmethod
    def parse_contracts(rows, spot):
        out = []
        for c in rows:
            sym = c["symbol"]
            out.append(ContractSpec("bitget", sym, c["baseCoin"].upper(), c["quoteCoin"], c["quoteCoin"], "linear",
                                    f(c.get("sizeMultiplier")) or 1.0, f(c.get("fundInterval")) or 8.0, f(c.get("maxFundRate") or c.get("fundRateCap")),
                                    -f(c["maxFundRate"]) if f(c.get("maxFundRate")) else None, "mark", f(c.get("sizeMultiplier")),
                                    None, f(c.get("maxLever")), None, c.get("symbolStatus", "normal") == "normal",
                                    sym if spot is None or sym in spot else None))
        return out

    @staticmethod
    def parse_snapshots(tickers, specs, ts):
        out = []
        for t in tickers:
            sp = specs.get(t["symbol"])
            if sp is None:
                continue
            mark = f(t.get("markPrice"))
            out.append(FundingSnapshot("bitget", sp.native, sp.asset, sp.quote, int(t.get("ts") or ts), f(t.get("fundingRate")),
                                       "predicted", sp.funding_interval_h, mechanics.next_settlement(int(t.get("ts") or ts), sp.funding_interval_h),
                                       RECONSTRUCTED, None, mark, f(t.get("indexPrice")), None, f(t.get("bidPr")), f(t.get("askPr")),
                                       (f(t.get("holdingAmount")) or 0) * (mark or 0) or None, f(t.get("usdtVolume") or t.get("quoteVolume")),
                                       sp.funding_cap, sp.funding_floor))
        return out

    @staticmethod
    def parse_history(rows, native):
        return sorted((FundingEvent("bitget", native, int(r["fundingTime"]), float(r["fundingRate"])) for r in rows), key=lambda e: e.ts)

    def contracts(self):
        if self._specs is None:
            rows = self.http.get("/api/v2/mix/market/contracts", {"productType": PT})["data"]
            try:
                spot = {s["symbol"] for s in self.http.get("/api/v2/spot/public/symbols")["data"]}
            except Exception:
                spot = None
            self._specs = self.parse_contracts(rows, spot)
        return self._specs

    def snapshots(self, natives=None):
        from ..models import now_ms
        specs = {c.native: c for c in self.contracts() if natives is None or c.native in natives}
        return self.parse_snapshots(self.http.get("/api/v2/mix/market/tickers", {"productType": PT})["data"], specs, now_ms())

    def funding_history(self, native, start_ms, end_ms):
        out = {}
        for page in range(1, 200):
            rows = self.http.get("/api/v2/mix/market/history-fund-rate", {"symbol": native, "productType": PT, "pageSize": 100, "pageNo": page})["data"]
            if not rows:
                break
            for e in self.parse_history(rows, native):
                if start_ms <= e.ts <= end_ms:
                    out[e.ts] = e
            if min(int(r["fundingTime"]) for r in rows) <= start_ms or len(rows) < 100:
                break
        return sorted(out.values(), key=lambda e: e.ts)

    def _candles(self, path, params, start_ms, end_ms, limit):
        out, b = {}, end_ms
        for _ in range(500):
            rows = self.http.get(path, {**params, "endTime": b, "limit": limit})["data"]
            if not rows:
                break
            for bar in hourly_bars(rows, 0, 1, 2, 3, 4, 6 if len(rows[0]) > 6 else None):
                if start_ms <= bar.ts <= end_ms:
                    out[bar.ts] = bar
            oldest = min(int(r[0]) for r in rows)
            if oldest <= start_ms or len(rows) < limit:
                break
            b = oldest - 1
        return sorted(out.values(), key=lambda x: x.ts)

    def perp_bars(self, native, start_ms, end_ms):
        return self._candles("/api/v2/mix/market/history-mark-candles", {"symbol": native, "productType": PT, "granularity": "1H"}, start_ms, end_ms, 200), "mark"

    def spot_bars(self, spot_native, start_ms, end_ms):
        return self._candles("/api/v2/spot/market/history-candles", {"symbol": spot_native, "granularity": "1h"}, start_ms, end_ms, 200)

    def perp_book(self, native, depth=20, spec=None):
        r = self.http.get("/api/v2/mix/market/merge-depth", {"symbol": native, "productType": PT, "limit": depth})["data"]
        return Book("bitget", native, [(float(p), float(s)) for p, s in r["bids"]], [(float(p), float(s)) for p, s in r["asks"]], int(r.get("ts") or 0))

    def spot_book(self, spot_native, depth=20):
        r = self.http.get("/api/v2/spot/market/orderbook", {"symbol": spot_native, "limit": depth})["data"]
        return Book("bitget", spot_native, [(float(p), float(s)) for p, s in r["bids"]], [(float(p), float(s)) for p, s in r["asks"]], int(r.get("ts") or 0))
