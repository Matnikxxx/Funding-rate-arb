"""Kraken Futures multi-collateral linear perpetuals (PF_* symbols, USD-quoted). Funding accrues HOURLY.
Kraken's ticker `fundingRate` is an ABSOLUTE amount (USD per contract per hour), not a percentage: the relative rate is
fundingRate / markPrice. Historical endpoint publishes `relativeFundingRate` directly. Spot legs are not offered
(Kraken spot is a different venue/API)."""
from __future__ import annotations

from datetime import datetime

from ..models import Bar, Book, ContractSpec, FundingEvent, FundingSnapshot, RECONSTRUCTED, HOUR_MS, now_ms
from .base import Exchange, Http, f, norm_asset
from .. import mechanics

BASE = "https://futures.kraken.com"


class Kraken(Exchange):
    name = "kraken"
    has_spot = False
    perp_fees = {"maker": 0.0002, "taker": 0.0005}
    spot_fees = {}

    def __init__(self, http=None):
        super().__init__(http or Http(BASE, min_interval_s=0.2))

    @staticmethod
    def _asset(sym):
        return norm_asset(sym.split("_")[1][:-3])

    @staticmethod
    def parse_tickers(rows, ts):
        specs, snaps = [], []
        for t in rows:
            sym = t.get("symbol", "")
            if not sym.startswith("PF_") or t.get("suspended"):
                continue
            a = Kraken._asset(sym)
            sp = ContractSpec("kraken", sym, a, "USD", "USD", "linear", 1.0, 1.0, None, None, "mark", None, None, None, None, True, None)
            specs.append(sp)
            mark = f(t.get("markPrice"))
            rel = (f(t.get("fundingRate")) / mark) if mark and f(t.get("fundingRate")) is not None else None
            pred = (f(t.get("fundingRatePrediction")) / mark) if mark and f(t.get("fundingRatePrediction")) is not None else None
            snaps.append(FundingSnapshot("kraken", sym, a, "USD", ts, rel, "current_period", 1.0, mechanics.next_settlement(ts, 1.0),
                                         RECONSTRUCTED, pred, mark, f(t.get("indexPrice")), None, f(t.get("bid")), f(t.get("ask")),
                                         (f(t.get("openInterest")) or 0) * (mark or 0) or None, f(t.get("volumeQuote"))))
        return specs, snaps

    @staticmethod
    def parse_history(rows, native):
        out = []
        for r in rows:
            ts = int(datetime.fromisoformat(r["timestamp"].replace("Z", "+00:00")).timestamp() * 1000)
            out.append(FundingEvent("kraken", native, ts, float(r["relativeFundingRate"]), 1.0))
        return sorted(out, key=lambda e: e.ts)

    def contracts(self):
        return self.parse_tickers(self.http.get("/derivatives/api/v3/tickers")["tickers"], now_ms())[0]

    def snapshots(self, natives=None):
        snaps = self.parse_tickers(self.http.get("/derivatives/api/v3/tickers")["tickers"], now_ms())[1]
        return [s for s in snaps if natives is None or s.native in natives]

    def funding_history(self, native, start_ms, end_ms):
        rows = self.http.get("/derivatives/api/v4/historicalfundingrates", {"symbol": native})["rates"]
        return [e for e in self.parse_history(rows, native) if start_ms <= e.ts <= end_ms]

    def perp_bars(self, native, start_ms, end_ms):
        def fetch(a, b):
            r = self.http.get(f"/api/charts/v1/mark/{native}/1h", {"from": a // 1000, "to": b // 1000})
            return [Bar(int(c["time"]), float(c["open"]), float(c["high"]), float(c["low"]), float(c["close"])) for c in r.get("candles", [])]
        return self.paginate_forward(fetch, start_ms, end_ms, 2000 * HOUR_MS), "mark"

    def perp_book(self, native, depth=20, spec=None):
        r = self.http.get("/derivatives/api/v3/orderbook", {"symbol": native})["orderBook"]
        return Book("kraken", native, [(float(p), float(s)) for p, s in r["bids"][:depth]], [(float(p), float(s)) for p, s in r["asks"][:depth]], 0)
