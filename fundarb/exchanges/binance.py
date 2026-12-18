"""Binance USD-M perpetuals (fapi) + spot. Public endpoints only.
premiumIndex.lastFundingRate is the CURRENT ESTIMATE for the next settlement (it moves until nextFundingTime), so it
is labelled 'predicted'. Default interval 8h; /fapi/v1/fundingInfo lists symbols with adjusted interval or cap/floor.
GitHub-hosted runners (US) receive HTTP 451 from fapi/api.binance.com; history then falls back to the official
public archive data.binance.vision (monthly/daily zip CSVs), which is the same exchange data."""
from __future__ import annotations

import csv
import io
import zipfile
from datetime import datetime, timezone

from ..models import Bar, Book, ContractSpec, FundingEvent, FundingSnapshot, EXCHANGE, HOUR_MS
from .base import Exchange, ExchangeError, Http, f, hourly_bars

FAPI = "https://fapi.binance.com"
SPOT = "https://api.binance.com"
VISION = "https://data.binance.vision"


class Binance(Exchange):
    name = "binance"
    perp_fees = {"maker": 0.0002, "taker": 0.0005}
    spot_fees = {"maker": 0.001, "taker": 0.001}

    def __init__(self, http=None):
        super().__init__(http or Http(FAPI, min_interval_s=0.1))
        self._info = None

    # ---- parsers ------------------------------------------------------------------------------------------
    @staticmethod
    def parse_contracts(exinfo: dict, funding_info: list, spot_symbols: set | None = None) -> list[ContractSpec]:
        fi = {x["symbol"]: x for x in funding_info or []}
        out = []
        for s in exinfo.get("symbols", []):
            if s.get("contractType") != "PERPETUAL":
                continue
            flt = {x["filterType"]: x for x in s.get("filters", [])}
            adj = fi.get(s["symbol"], {})
            out.append(ContractSpec(
                "binance", s["symbol"], s["baseAsset"].upper(), s["quoteAsset"], s.get("marginAsset", s["quoteAsset"]),
                "linear", 1.0, float(adj.get("fundingIntervalHours") or 8), f(adj.get("adjustedFundingRateCap")),
                f(adj.get("adjustedFundingRateFloor")), "mark", f(flt.get("LOT_SIZE", {}).get("stepSize")),
                f(flt.get("PRICE_FILTER", {}).get("tickSize")), None, (f(s.get("maintMarginPercent")) or 0) / 100 or None,
                s.get("status") == "TRADING",
                s["symbol"] if spot_symbols is None or s["symbol"] in spot_symbols else None))
        return out

    @staticmethod
    def parse_snapshots(premium: list, books: list, tickers: list, specs: dict) -> list[FundingSnapshot]:
        bk = {b["symbol"]: b for b in books or []}
        tk = {t["symbol"]: t for t in tickers or []}
        out = []
        for p in premium:
            s = p["symbol"]
            sp = specs.get(s)
            if sp is None:
                continue
            b, t = bk.get(s, {}), tk.get(s, {})
            out.append(FundingSnapshot(
                "binance", s, sp.asset, sp.quote, int(p.get("time") or 0), f(p.get("lastFundingRate")), "predicted",
                sp.funding_interval_h, int(p["nextFundingTime"]) if p.get("nextFundingTime") else None, EXCHANGE, None,
                f(p.get("markPrice")), f(p.get("indexPrice")), None, f(b.get("bidPrice")), f(b.get("askPrice")),
                None, f(t.get("quoteVolume")), sp.funding_cap, sp.funding_floor))
        return out

    @staticmethod
    def parse_history(rows: list, native: str) -> list[FundingEvent]:
        return [FundingEvent("binance", native, int(r["fundingTime"]), float(r["fundingRate"]), None, f(r.get("markPrice")))
                for r in rows]

    @staticmethod
    def parse_vision_funding(csv_text: str, native: str) -> list[FundingEvent]:
        """columns: calc_time,funding_interval_hours,last_funding_rate"""
        out = []
        for r in csv.DictReader(io.StringIO(csv_text)):
            out.append(FundingEvent("binance", native, int(r["calc_time"]), float(r["last_funding_rate"]),
                                    f(r.get("funding_interval_hours"))))
        return out

    @staticmethod
    def parse_klines(rows) -> list[Bar]:
        return hourly_bars(rows, 0, 1, 2, 3, 4, 7)

    # ---- fetchers -----------------------------------------------------------------------------------------
    # shortcut: when fapi is geo-blocked, history still comes from data.binance.vision, but the contract
    # list cannot; fall back to these USDT perps with default specs (interval is re-inferred from events).
    FALLBACK_ASSETS = ("BTC", "ETH", "SOL", "XRP", "DOGE")
    spec_source = "exchange_api"

    def contracts(self):
        if self._info is None:
            try:
                ex = self.http.get("/fapi/v1/exchangeInfo")
            except ExchangeError as e:
                if e.category != "geo_blocked":
                    raise
                self.spec_source = "reconstructed_static"
                self._info = [ContractSpec("binance", f"{a}USDT", a, "USDT", "USDT", "linear", 1.0, 8.0, None, None, "mark",
                                           None, None, None, None, True, f"{a}USDT") for a in self.FALLBACK_ASSETS]
                return self._info
            try:
                fi = self.http.get("/fapi/v1/fundingInfo")
            except ExchangeError:
                fi = []
            try:
                sp = {s["symbol"] for s in self.http.get("/api/v3/exchangeInfo", base=SPOT)["symbols"] if s.get("status") == "TRADING"}
            except ExchangeError:
                sp = None
            self._info = self.parse_contracts(ex, fi, sp)
        return self._info

    def snapshots(self, natives=None):
        specs = {c.native: c for c in self.contracts() if natives is None or c.native in natives}
        prem = self.http.get("/fapi/v1/premiumIndex")
        books = self.http.get("/fapi/v1/ticker/bookTicker")
        tick = self.http.get("/fapi/v1/ticker/24hr")
        return self.parse_snapshots(prem, books, tick, specs)

    def funding_history(self, native, start_ms, end_ms):
        try:
            out, a = [], start_ms
            while a < end_ms:
                rows = self.http.get("/fapi/v1/fundingRate", {"symbol": native, "startTime": a, "endTime": end_ms, "limit": 1000})
                if not rows:
                    break
                out += self.parse_history(rows, native)
                a = int(rows[-1]["fundingTime"]) + 1
                if len(rows) < 1000:
                    break
            return out
        except ExchangeError as ex:
            if ex.category not in ("geo_blocked", "http", "network"):
                raise
            return self._vision_funding(native, start_ms, end_ms)

    def _vision_zip_rows(self, path):
        r = self.http.s.get(VISION + path, timeout=60)
        if r.status_code == 404:
            return None
        if r.status_code != 200:
            raise ExchangeError("http", f"{r.status_code} {path}")
        z = zipfile.ZipFile(io.BytesIO(r.content))
        return z.read(z.namelist()[0]).decode()

    def _months(self, start_ms, end_ms):
        d = datetime.fromtimestamp(start_ms / 1000, timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        e = datetime.fromtimestamp(end_ms / 1000, timezone.utc)
        while d <= e:
            yield d.strftime("%Y-%m")
            d = d.replace(year=d.year + (d.month == 12), month=d.month % 12 + 1)

    def _vision_funding(self, native, start_ms, end_ms):
        out = []
        for m in self._months(start_ms, end_ms):
            txt = self._vision_zip_rows(f"/data/futures/um/monthly/fundingRate/{native}/{native}-fundingRate-{m}.zip")
            if txt:
                out += [e for e in self.parse_vision_funding(txt, native) if start_ms <= e.ts <= end_ms]
        return sorted(out, key=lambda e: e.ts)

    def _vision_klines(self, market_path, native, start_ms, end_ms):
        bars = []
        for m in self._months(start_ms, end_ms):
            txt = self._vision_zip_rows(f"{market_path}/{native}/1h/{native}-1h-{m}.zip")
            if txt:
                rows = [r for r in csv.reader(io.StringIO(txt)) if r and r[0][:1].isdigit()]
                bars += self.parse_klines(rows)
        return [b for b in sorted(bars, key=lambda b: b.ts) if start_ms <= b.ts <= end_ms]

    def _klines(self, path, params, base, start_ms, end_ms, limit):
        out, a = [], start_ms
        while a < end_ms:
            rows = self.http.get(path, {**params, "interval": "1h", "startTime": a, "endTime": end_ms, "limit": limit}, base=base)
            if not rows:
                break
            out += self.parse_klines(rows)
            a = int(rows[-1][0]) + HOUR_MS
            if len(rows) < limit:
                break
        return out

    def perp_bars(self, native, start_ms, end_ms):
        try:
            return self._klines("/fapi/v1/markPriceKlines", {"symbol": native}, None, start_ms, end_ms, 1500), "mark"
        except ExchangeError as ex:
            if ex.category not in ("geo_blocked", "http", "network"):
                raise
            return self._vision_klines("/data/futures/um/monthly/markPriceKlines", native, start_ms, end_ms), "mark"

    def spot_bars(self, spot_native, start_ms, end_ms):
        try:
            return self._klines("/api/v3/klines", {"symbol": spot_native}, SPOT, start_ms, end_ms, 1000)
        except ExchangeError as ex:
            if ex.category not in ("geo_blocked", "http", "network"):
                raise
            return self._vision_klines("/data/spot/monthly/klines", spot_native, start_ms, end_ms)

    def perp_book(self, native, depth=20, spec=None):
        r = self.http.get("/fapi/v1/depth", {"symbol": native, "limit": depth})
        return Book("binance", native, [(float(p), float(s)) for p, s in r["bids"]], [(float(p), float(s)) for p, s in r["asks"]], int(r.get("T") or 0))

    def spot_book(self, spot_native, depth=20):
        r = self.http.get("/api/v3/depth", {"symbol": spot_native, "limit": depth}, base=SPOT)
        return Book("binance", spot_native, [(float(p), float(s)) for p, s in r["bids"]], [(float(p), float(s)) for p, s in r["asks"]], 0)
