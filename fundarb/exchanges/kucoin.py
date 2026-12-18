"""KuCoin Futures (USDT-margined, linear '...USDTM' symbols) + KuCoin spot. contracts/active gives fundingFeeRate
(current period, settles at the next funding time) and predictedFundingFeeRate; nextFundingRateTime is a COUNTDOWN in
ms, converted to an absolute timestamp. fundingRateGranularity is in ms. Asset code XBT is normalised to BTC.
Perp candles are last-trade klines (KuCoin publishes no public mark-price klines): labelled 'last'."""
from __future__ import annotations

from ..models import Book, ContractSpec, FundingEvent, FundingSnapshot, EXCHANGE, HOUR_MS, now_ms
from .base import Exchange, Http, f, norm_asset

BASE = "https://api-futures.kucoin.com"
SPOT = "https://api.kucoin.com"


class KuCoin(Exchange):
    name = "kucoin"
    perp_fees = {"maker": 0.0002, "taker": 0.0006}
    spot_fees = {"maker": 0.001, "taker": 0.001}

    def __init__(self, http=None):
        super().__init__(http or Http(BASE, min_interval_s=0.15))
        self._raw = None

    @staticmethod
    def parse_contracts(rows):
        out = []
        for c in rows:
            if c.get("isInverse") or not c["symbol"].endswith("USDTM"):
                continue
            a = norm_asset(c["baseCurrency"])
            out.append(ContractSpec("kucoin", c["symbol"], a, c["quoteCurrency"], c.get("settleCurrency", "USDT"), "linear",
                                    float(c["multiplier"]), (f(c.get("fundingRateGranularity")) or 8 * HOUR_MS) / HOUR_MS,
                                    f(c.get("fundingRateCap")), f(c.get("fundingRateFloor")), "mark", float(c["multiplier"]) * (f(c.get("lotSize")) or 1),
                                    f(c.get("tickSize")), f(c.get("maxLeverage")), f(c.get("maintainMargin")), c.get("status") == "Open",
                                    f"{a}-{c['quoteCurrency']}"))
        return out

    @staticmethod
    def parse_snapshots(rows, specs, ts):
        out = []
        for c in rows:
            sp = specs.get(c["symbol"])
            if sp is None:
                continue
            mark = f(c.get("markPrice"))
            nxt = ts + int(c["nextFundingRateTime"]) if c.get("nextFundingRateTime") is not None else None
            out.append(FundingSnapshot("kucoin", sp.native, sp.asset, sp.quote, ts, f(c.get("fundingFeeRate")), "current_period",
                                       sp.funding_interval_h, nxt, EXCHANGE, f(c.get("predictedFundingFeeRate")), mark,
                                       f(c.get("indexPrice")), None, None, None,
                                       (f(c.get("openInterest")) or 0) * sp.contract_size * (mark or 0) or None, f(c.get("turnoverOf24h")),
                                       sp.funding_cap, sp.funding_floor))
        return out

    @staticmethod
    def parse_history(rows, native):
        return sorted((FundingEvent("kucoin", native, int(r["timepoint"]), float(r["fundingRate"])) for r in rows), key=lambda e: e.ts)

    def contracts(self):
        if self._raw is None:
            self._raw = self.http.get("/api/v1/contracts/active")["data"]
        return self.parse_contracts(self._raw)

    def snapshots(self, natives=None):
        rows = self.http.get("/api/v1/contracts/active")["data"]
        self._raw = rows
        specs = {c.native: c for c in self.parse_contracts(rows) if natives is None or c.native in natives}
        snaps = self.parse_snapshots(rows, specs, now_ms())
        for s in snaps:                          # bid/ask: one bulk ticker call exists only per symbol; keep it to the subset
            if natives is not None:
                try:
                    t = self.http.get("/api/v1/ticker", {"symbol": s.native})["data"]
                    s.bid, s.ask = f(t.get("bestBidPrice")), f(t.get("bestAskPrice"))
                except Exception:
                    pass
        return snaps

    def funding_history(self, native, start_ms, end_ms):
        def fetch(a, b):
            return self.parse_history(self.http.get("/api/v1/contract/funding-rates", {"symbol": native, "from": a, "to": b})["data"] or [], native)
        return self.paginate_forward(fetch, start_ms, end_ms, 100 * 8 * HOUR_MS)

    # the futures kline endpoint returns at most 200 candles per request
    def perp_bars(self, native, start_ms, end_ms):
        from ..models import Bar
        def fetch(a, b):
            rows = self.http.get("/api/v1/kline/query", {"symbol": native, "granularity": 60, "from": a, "to": b})["data"] or []
            return [Bar(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), f(r[6]) if len(r) > 6 else None) for r in rows]
        return self.paginate_forward(fetch, start_ms, end_ms, 199 * HOUR_MS), "last"

    def spot_bars(self, spot_native, start_ms, end_ms):
        from ..models import Bar
        def fetch(a, b):
            rows = self.http.get("/api/v1/market/candles", {"type": "1hour", "symbol": spot_native, "startAt": a // 1000, "endAt": b // 1000}, base=SPOT)["data"] or []
            return [Bar(int(r[0]) * 1000, float(r[1]), float(r[3]), float(r[4]), float(r[2]), f(r[6])) for r in rows]
        return self.paginate_forward(fetch, start_ms, end_ms, 1400 * HOUR_MS)

    def perp_book(self, native, depth=20, spec=None):
        r = self.http.get("/api/v1/level2/depth20", {"symbol": native})["data"]
        cs = spec.contract_size if spec else 1.0
        return Book("kucoin", native, [(float(p), float(s) * cs) for p, s in r["bids"]], [(float(p), float(s) * cs) for p, s in r["asks"]], int(r.get("ts") or 0) // 1_000_000)

    def spot_book(self, spot_native, depth=20):
        r = self.http.get("/api/v1/market/orderbook/level2_20", {"symbol": spot_native}, base=SPOT)["data"]
        return Book("kucoin", spot_native, [(float(p), float(s)) for p, s in r["bids"]], [(float(p), float(s)) for p, s in r["asks"]], int(r.get("time") or 0))
