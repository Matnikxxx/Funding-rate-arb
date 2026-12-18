"""OKX USDT-margined (linear) and coin-margined (inverse) swaps + spot.
public/funding-rate: fundingRate = rate for the CURRENT period that settles at fundingTime (still moving -> labelled
'current_period'); interval = nextFundingTime - fundingTime. Linear ctVal is base per contract; inverse ctVal is USD per
contract. Funding history is only published for roughly the last 3 months (documented limitation)."""
from __future__ import annotations

from ..models import Bar, Book, ContractSpec, FundingEvent, FundingSnapshot, EXCHANGE, HOUR_MS
from .base import Exchange, Http, f, hourly_bars

BASE = "https://www.okx.com"


class OKX(Exchange):
    name = "okx"
    history_note = "funding-rate-history covers ~3 months only"
    perp_fees = {"maker": 0.0002, "taker": 0.0005}
    spot_fees = {"maker": 0.0008, "taker": 0.001}

    def __init__(self, http=None, quotes=("USDT",)):
        super().__init__(http or Http(BASE, min_interval_s=0.12))
        self.quotes = quotes
        self._specs = None

    @staticmethod
    def parse_contracts(instr: list, spot: set | None) -> list[ContractSpec]:
        out = []
        for s in instr:
            inst = s["instId"]
            base, quote = (s.get("uly") or s.get("instFamily") or "").split("-")[:2]
            kind = "inverse" if s.get("ctType") == "inverse" else "linear"
            spot_id = f"{base}-{quote}"
            out.append(ContractSpec(
                "okx", inst, base.upper(), quote, s.get("settleCcy") or quote, kind, float(s["ctVal"]), 8.0, None, None, "mark",
                f(s.get("lotSz")), f(s.get("tickSz")), f(s.get("lever")), None, s.get("state") == "live",
                spot_id if spot is None or spot_id in spot else None))
        return out

    @staticmethod
    def parse_funding(row: dict, spec: ContractSpec, ts: int) -> FundingSnapshot:
        ft, nft = int(row["fundingTime"]), int(row["nextFundingTime"]) if row.get("nextFundingTime") else None
        interval = (nft - ft) / HOUR_MS if nft else spec.funding_interval_h
        return FundingSnapshot("okx", spec.native, spec.asset, spec.quote, ts, f(row.get("fundingRate")), "current_period",
                               interval, ft, EXCHANGE, f(row.get("nextFundingRate")), cap=f(row.get("maxFundingRate")),
                               floor=f(row.get("minFundingRate")))

    @staticmethod
    def parse_history(rows, native):
        return sorted((FundingEvent("okx", native, int(r["fundingTime"]), float(r.get("realizedRate") or r["fundingRate"])) for r in rows),
                      key=lambda e: e.ts)

    def contracts(self):
        if self._specs is None:
            instr = [s for s in self.http.get("/api/v5/public/instruments", {"instType": "SWAP"})["data"]
                     if s.get("settleCcy") in self.quotes or s.get("ctType") == "inverse"]
            try:
                spot = {s["instId"] for s in self.http.get("/api/v5/public/instruments", {"instType": "SPOT"})["data"]}
            except Exception:
                spot = None
            self._specs = self.parse_contracts(instr, spot)
        return self._specs

    def snapshots(self, natives=None):
        specs = {c.native: c for c in self.contracts() if natives is None or c.native in natives}
        tick = {t["instId"]: t for t in self.http.get("/api/v5/market/tickers", {"instType": "SWAP"})["data"]}
        mark = {t["instId"]: f(t["markPx"]) for t in self.http.get("/api/v5/public/mark-price", {"instType": "SWAP"})["data"]}
        oi = {t["instId"]: t for t in self.http.get("/api/v5/public/open-interest", {"instType": "SWAP"})["data"]}
        out = []
        for native, sp in specs.items():          # OKX funding-rate is per instrument: keep `natives` small
            if native not in tick:
                continue
            r = self.http.get("/api/v5/public/funding-rate", {"instId": native})["data"]
            if not r:
                continue
            s = self.parse_funding(r[0], sp, int(tick[native].get("ts") or 0))
            t = tick[native]
            s.mark, s.bid, s.ask = mark.get(native), f(t.get("bidPx")), f(t.get("askPx"))
            last = f(t.get("last")) or 0
            vol_base = f(t.get("volCcy24h")) or 0
            s.volume_24h_usd = vol_base * last if sp.kind == "linear" else (f(t.get("vol24h")) or 0) * sp.contract_size
            o = oi.get(native, {})
            s.open_interest_usd = f(o.get("oiUsd")) or ((f(o.get("oiCcy")) or 0) * last or None)
            out.append(s)
        return out

    def funding_history(self, native, start_ms, end_ms):
        out, after = {}, end_ms + 1
        for _ in range(400):
            rows = self.http.get("/api/v5/public/funding-rate-history", {"instId": native, "after": after, "limit": 100})["data"]
            if not rows:
                break
            for e in self.parse_history(rows, native):
                if start_ms <= e.ts <= end_ms:
                    out[e.ts] = e
            oldest = min(int(r["fundingTime"]) for r in rows)
            if oldest <= start_ms or len(rows) < 100:
                break
            after = oldest
        return sorted(out.values(), key=lambda e: e.ts)

    def _candles(self, path, inst, start_ms, end_ms, vol_i):
        out, after = {}, end_ms + 1
        for _ in range(2000):
            rows = self.http.get(path, {"instId": inst, "bar": "1H", "after": after, "limit": 100})["data"]
            if not rows:
                break
            for b in hourly_bars(rows, 0, 1, 2, 3, 4, vol_i):
                if start_ms <= b.ts <= end_ms:
                    out[b.ts] = b
            oldest = min(int(r[0]) for r in rows)
            if oldest <= start_ms:
                break
            after = oldest
        return sorted(out.values(), key=lambda b: b.ts)

    def perp_bars(self, native, start_ms, end_ms):
        return self._candles("/api/v5/market/history-mark-price-candles", native, start_ms, end_ms, None), "mark"

    def spot_bars(self, spot_native, start_ms, end_ms):
        return self._candles("/api/v5/market/history-candles", spot_native, start_ms, end_ms, 7)

    def perp_book(self, native, depth=20, spec=None):
        r = self.http.get("/api/v5/market/books", {"instId": native, "sz": depth})["data"][0]
        cs = spec.contract_size if spec and spec.kind == "linear" else 1.0      # sizes are in contracts
        return Book("okx", native, [(float(x[0]), float(x[1]) * cs) for x in r["bids"]], [(float(x[0]), float(x[1]) * cs) for x in r["asks"]], int(r["ts"]))

    def spot_book(self, spot_native, depth=20):
        r = self.http.get("/api/v5/market/books", {"instId": spot_native, "sz": depth})["data"][0]
        return Book("okx", spot_native, [(float(x[0]), float(x[1])) for x in r["bids"]], [(float(x[0]), float(x[1])) for x in r["asks"]], int(r["ts"]))
