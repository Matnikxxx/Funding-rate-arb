"""Bybit v5 linear perpetuals + spot. tickers.fundingRate is the predicted rate for nextFundingTime.
instruments-info.fundingInterval is in MINUTES (480 = 8h; some symbols 60/120/240). Bybit refuses US IPs (403),
so it usually fails on GitHub-hosted runners: that is recorded, never hidden."""
from __future__ import annotations

from ..models import Bar, Book, ContractSpec, FundingEvent, FundingSnapshot, EXCHANGE, HOUR_MS
from .base import Exchange, Http, f, hourly_bars

BASE = "https://api.bybit.com"


class Bybit(Exchange):
    name = "bybit"
    perp_fees = {"maker": 0.0002, "taker": 0.00055}
    spot_fees = {"maker": 0.001, "taker": 0.001}

    def __init__(self, http=None):
        super().__init__(http or Http(BASE, min_interval_s=0.1))
        self._specs = None

    @staticmethod
    def parse_contracts(instr: list, spot: set | None) -> list[ContractSpec]:
        out = []
        for s in instr:
            if s.get("contractType") != "LinearPerpetual":
                continue
            sym = s["symbol"]
            out.append(ContractSpec(
                "bybit", sym, s["baseCoin"].upper(), s["quoteCoin"], s.get("settleCoin", s["quoteCoin"]), "linear", 1.0,
                (f(s.get("fundingInterval")) or 480) / 60, f(s.get("upperFundingRate")), f(s.get("lowerFundingRate")), "mark",
                f((s.get("lotSizeFilter") or {}).get("qtyStep")), f((s.get("priceFilter") or {}).get("tickSize")),
                f((s.get("leverageFilter") or {}).get("maxLeverage")), None, s.get("status") == "Trading",
                sym if spot is None or sym in spot else None))
        return out

    @staticmethod
    def parse_snapshots(tickers: list, specs: dict, ts: int) -> list[FundingSnapshot]:
        out = []
        for t in tickers:
            sp = specs.get(t["symbol"])
            if sp is None:
                continue
            out.append(FundingSnapshot(
                "bybit", t["symbol"], sp.asset, sp.quote, ts, f(t.get("fundingRate")), "predicted", sp.funding_interval_h,
                int(t["nextFundingTime"]) if t.get("nextFundingTime") not in (None, "", "0") else None, EXCHANGE, None,
                f(t.get("markPrice")), f(t.get("indexPrice")), None, f(t.get("bid1Price")), f(t.get("ask1Price")),
                f(t.get("openInterestValue")), f(t.get("turnover24h")), sp.funding_cap, sp.funding_floor))
        return out

    @staticmethod
    def parse_history(rows, native):
        return sorted((FundingEvent("bybit", native, int(r["fundingRateTimestamp"]), float(r["fundingRate"])) for r in rows),
                      key=lambda e: e.ts)

    def _list(self, path, params):
        out, cursor = [], None
        for _ in range(50):
            r = self.http.get(path, {**params, **({"cursor": cursor} if cursor else {})})
            res = r.get("result") or {}
            out += res.get("list") or []
            cursor = res.get("nextPageCursor")
            if not cursor:
                break
        return out

    def contracts(self):
        if self._specs is None:
            instr = self._list("/v5/market/instruments-info", {"category": "linear", "limit": 1000})
            try:
                spot = {s["symbol"] for s in self._list("/v5/market/instruments-info", {"category": "spot", "limit": 1000})}
            except Exception:
                spot = None
            self._specs = self.parse_contracts(instr, spot)
        return self._specs

    def snapshots(self, natives=None):
        specs = {c.native: c for c in self.contracts() if natives is None or c.native in natives}
        r = self.http.get("/v5/market/tickers", {"category": "linear"})
        return self.parse_snapshots(r["result"]["list"], specs, int(r.get("time") or 0))

    def funding_history(self, native, start_ms, end_ms):
        out, b = {}, end_ms
        for _ in range(500):
            r = self.http.get("/v5/market/funding/history", {"category": "linear", "symbol": native, "startTime": start_ms, "endTime": b, "limit": 200})
            rows = r["result"]["list"]
            if not rows:
                break
            for e in self.parse_history(rows, native):
                out[e.ts] = e
            oldest = min(int(x["fundingRateTimestamp"]) for x in rows)
            if len(rows) < 200 or oldest <= start_ms:
                break
            b = oldest - 1
        return sorted(out.values(), key=lambda e: e.ts)

    def _kline(self, path, params, start_ms, end_ms):
        out, b = {}, end_ms
        for _ in range(500):
            r = self.http.get(path, {**params, "interval": "60", "start": start_ms, "end": b, "limit": 1000})
            rows = r["result"]["list"]
            if not rows:
                break
            for bar in hourly_bars(rows, 0, 1, 2, 3, 4, 6 if len(rows[0]) > 6 else None):
                out[bar.ts] = bar
            oldest = min(int(x[0]) for x in rows)
            if len(rows) < 1000 or oldest <= start_ms:
                break
            b = oldest - 1
        return sorted(out.values(), key=lambda x: x.ts)

    def perp_bars(self, native, start_ms, end_ms):
        return self._kline("/v5/market/mark-price-kline", {"category": "linear", "symbol": native}, start_ms, end_ms), "mark"

    def spot_bars(self, spot_native, start_ms, end_ms):
        return self._kline("/v5/market/kline", {"category": "spot", "symbol": spot_native}, start_ms, end_ms)

    def _book(self, cat, native, depth):
        r = self.http.get("/v5/market/orderbook", {"category": cat, "symbol": native, "limit": depth})["result"]
        return Book("bybit", native, [(float(p), float(s)) for p, s in r["b"]], [(float(p), float(s)) for p, s in r["a"]], int(r.get("ts") or 0))

    def perp_book(self, native, depth=20, spec=None):
        return self._book("linear", native, max(depth, 1) if depth <= 500 else 500)

    def spot_book(self, spot_native, depth=20):
        return self._book("spot", spot_native, min(depth, 200))
