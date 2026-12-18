"""Gate USDT-margined perpetual futures + spot. contracts[].funding_rate is the rate applied at funding_next_apply
(current period, labelled 'current_period'); funding_interval is in SECONDS; sizes are in contracts of
quanto_multiplier base units. Mark-price candles use the 'mark_' contract prefix. Gate spot candle rows are
[t, quote_volume, close, high, low, open, base_volume, closed] (note the column order)."""
from __future__ import annotations

from ..models import Bar, Book, ContractSpec, FundingEvent, FundingSnapshot, EXCHANGE, HOUR_MS
from .base import Exchange, Http, f

BASE = "https://api.gateio.ws/api/v4"


class Gate(Exchange):
    name = "gate"
    perp_fees = {"maker": 0.0002, "taker": 0.0005}
    spot_fees = {"maker": 0.002, "taker": 0.002}     # VIP0 spot; GT discounts ignored (conservative)

    def __init__(self, http=None):
        super().__init__(http or Http(BASE, min_interval_s=0.12))
        self._raw = None

    @staticmethod
    def parse_contracts(rows: list, spot: set | None) -> list[ContractSpec]:
        out = []
        for c in rows:
            base, quote = c["name"].split("_")[:2]
            out.append(ContractSpec("gate", c["name"], base.upper(), quote, quote, "linear", float(c["quanto_multiplier"]),
                                    (f(c.get("funding_interval")) or 28800) / 3600, f(c.get("funding_rate_limit")),
                                    -f(c["funding_rate_limit"]) if f(c.get("funding_rate_limit")) else None, "mark",
                                    1.0, f(c.get("order_price_round")), f(c.get("leverage_max")), f(c.get("maintenance_rate")),
                                    not c.get("in_delisting", False), c["name"] if spot is None or c["name"] in spot else None))
        return out

    @staticmethod
    def parse_snapshots(rows: list, tickers: list, specs: dict, ts: int) -> list[FundingSnapshot]:
        tk = {t["contract"]: t for t in tickers or []}
        out = []
        for c in rows:
            sp = specs.get(c["name"])
            if sp is None:
                continue
            t = tk.get(c["name"], {})
            nxt = int(float(c["funding_next_apply"]) * 1000) if c.get("funding_next_apply") else None
            mark = f(c.get("mark_price"))
            oi = (f(t.get("total_size")) or 0) * sp.contract_size * (mark or 0)
            out.append(FundingSnapshot("gate", sp.native, sp.asset, sp.quote, ts, f(c.get("funding_rate")), "current_period",
                                       sp.funding_interval_h, nxt, EXCHANGE, f(c.get("funding_rate_indicative")), mark,
                                       f(c.get("index_price")), None, f(t.get("highest_bid")), f(t.get("lowest_ask")),
                                       oi or None, f(t.get("volume_24h_quote")), sp.funding_cap, sp.funding_floor))
        return out

    @staticmethod
    def parse_history(rows, native):
        return sorted((FundingEvent("gate", native, int(r["t"]) * 1000, float(r["r"])) for r in rows), key=lambda e: e.ts)

    def contracts(self):
        if self._raw is None:
            self._raw = self.http.get("/futures/usdt/contracts")
            try:
                self._spot = {p["id"] for p in self.http.get("/spot/currency_pairs")}
            except Exception:
                self._spot = None
        return self.parse_contracts(self._raw, self._spot)

    def snapshots(self, natives=None):
        from ..models import now_ms
        specs = {c.native: c for c in self.contracts() if natives is None or c.native in natives}
        rows = self.http.get("/futures/usdt/contracts")
        self._raw = rows
        return self.parse_snapshots(rows, self.http.get("/futures/usdt/tickers"), specs, now_ms())

    def funding_history(self, native, start_ms, end_ms):
        def fetch(a, b):
            return self.parse_history(self.http.get("/futures/usdt/funding_rate", {"contract": native, "from": a // 1000, "to": b // 1000, "limit": 1000}), native)
        # the endpoint rejects "from" older than 180 days
        return self.paginate_forward(fetch, max(start_ms, end_ms - 179 * 24 * HOUR_MS), end_ms, 1000 * HOUR_MS)

    def _candles(self, path, params, start_ms, end_ms, parse):
        def fetch(a, b):
            return parse(self.http.get(path, {**params, "interval": "1h", "from": a // 1000, "to": b // 1000}))
        return self.paginate_forward(fetch, start_ms, end_ms, 900 * HOUR_MS)

    def perp_bars(self, native, start_ms, end_ms):
        parse = lambda rows: [Bar(int(r["t"]) * 1000, float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"]), f(r.get("sum"))) for r in rows]
        return self._candles("/futures/usdt/candlesticks", {"contract": "mark_" + native}, start_ms, end_ms, parse), "mark"

    def spot_bars(self, spot_native, start_ms, end_ms):
        parse = lambda rows: [Bar(int(r[0]) * 1000, float(r[5]), float(r[3]), float(r[4]), float(r[2]), f(r[1])) for r in rows]
        return self._candles("/spot/candlesticks", {"currency_pair": spot_native}, start_ms, end_ms, parse)

    def perp_book(self, native, depth=20, spec=None):
        r = self.http.get("/futures/usdt/order_book", {"contract": native, "limit": depth})
        cs = spec.contract_size if spec else 1.0
        return Book("gate", native, [(float(x["p"]), float(x["s"]) * cs) for x in r["bids"]], [(float(x["p"]), float(x["s"]) * cs) for x in r["asks"]],
                    int(float(r.get("current") or 0) * 1000))

    def spot_book(self, spot_native, depth=20):
        r = self.http.get("/spot/order_book", {"currency_pair": spot_native, "limit": depth})
        return Book("gate", spot_native, [(float(p), float(s)) for p, s in r["bids"]], [(float(p), float(s)) for p, s in r["asks"]], int(r.get("current") or 0))
