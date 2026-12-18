"""Public, read-only REST plumbing shared by every adapter. There is deliberately no signing, no API key handling and
no order endpoint anywhere in this package (tests/test_safety.py enforces it)."""
from __future__ import annotations

import logging
import random
import time

import requests

from ..models import ContractSpec, FundingEvent, FundingSnapshot, Bar, Book, HOUR_MS

log = logging.getLogger("fundarb.http")


class ExchangeError(Exception):
    def __init__(self, category: str, msg: str):
        super().__init__(f"[{category}] {msg}")
        self.category = category     # network | rate_limit | geo_blocked | http | parse | unsupported


RETRYABLE = {"network", "rate_limit", "http_5xx"}


class Http:
    """requests.Session with retry/backoff, a minimum spacing between calls (rate limit), and latency stats."""

    def __init__(self, base: str, *, min_interval_s=0.12, timeout=15, retries=3, sleep=time.sleep, session=None):
        self.base, self.min_interval, self.timeout, self.retries, self.sleep = base.rstrip("/"), min_interval_s, timeout, retries, sleep
        self.s = session or requests.Session()
        self.s.headers["User-Agent"] = "fundarb-research/1.0 (public market data, read-only)"
        self._last = 0.0
        self.calls = 0
        self.errors: dict[str, int] = {}
        self.latencies: list[float] = []

    def _req(self, method, path, params=None, json=None, base=None):
        url = (base or self.base) + path
        last = None
        for attempt in range(self.retries + 1):
            wait = self.min_interval - (time.monotonic() - self._last)
            if wait > 0:
                self.sleep(wait)
            self._last = time.monotonic()
            t0 = time.perf_counter()
            try:
                self.calls += 1
                r = self.s.request(method, url, params=params, json=json, timeout=self.timeout)
                self.latencies.append((time.perf_counter() - t0) * 1000)
                if r.status_code in (418, 429):
                    raise ExchangeError("rate_limit", f"{r.status_code} {url}")
                if r.status_code in (403, 451) and ("restricted" in r.text.lower() or "country" in r.text.lower()
                                                     or "cloudfront" in r.text.lower() or r.status_code == 451):
                    raise ExchangeError("geo_blocked", f"{r.status_code} {url}: {r.text[:120]}")
                if r.status_code >= 500:
                    raise ExchangeError("http_5xx", f"{r.status_code} {url}")
                if r.status_code >= 400:
                    raise ExchangeError("http", f"{r.status_code} {url}: {r.text[:200]}")
                return r.json()
            except requests.RequestException as ex:
                last = ExchangeError("network", f"{type(ex).__name__} {url}: {str(ex)[:160]}")
            except ValueError as ex:
                last = ExchangeError("parse", f"bad JSON from {url}: {ex}")
            except ExchangeError as ex:
                last = ex
            self.errors[last.category] = self.errors.get(last.category, 0) + 1
            if last.category not in RETRYABLE or attempt == self.retries:
                raise last
            self.sleep(min(30, 0.5 * 2 ** attempt * (4 if last.category == "rate_limit" else 1)) + random.random() * 0.2)
        raise last

    def get(self, path, params=None, base=None):
        return self._req("GET", path, params=params, base=base)

    def post(self, path, json=None, base=None):
        return self._req("POST", path, json=json, base=base)

    def stats(self):
        lat = sorted(self.latencies)
        return {"calls": self.calls, "errors": dict(self.errors),
                "latency_ms_p50": lat[len(lat) // 2] if lat else None, "latency_ms_max": lat[-1] if lat else None}


def f(x):
    try:
        return None if x in (None, "") else float(x)
    except (TypeError, ValueError):
        return None


ASSET_ALIASES = {"XBT": "BTC"}


def norm_asset(a: str) -> str:
    a = (a or "").upper()
    return ASSET_ALIASES.get(a, a)


class Exchange:
    """Adapter contract. Parsers are static/pure (unit-tested on recorded payloads); fetchers do HTTP only.
    Fee defaults are the public base (no VIP, no rebates) taker/maker schedule at the time of writing; they are
    configuration, verified only by documentation, and can be overridden in config/fundarb.json."""
    name = "base"
    funding_ws = False
    has_spot = True
    has_history = True
    history_note = ""
    perp_fees = {"maker": 0.0002, "taker": 0.0005}
    spot_fees = {"maker": 0.001, "taker": 0.001}
    funding_settlement_delay_s = 0   # documented exchange processing delay around settlement, if any

    def __init__(self, http: Http | None = None):
        self.http = http

    # ---- required -----------------------------------------------------------------------------------------
    def contracts(self) -> list[ContractSpec]:
        raise NotImplementedError

    def snapshots(self, natives: list[str] | None = None) -> list[FundingSnapshot]:
        raise NotImplementedError

    def funding_history(self, native: str, start_ms: int, end_ms: int) -> list[FundingEvent]:
        raise NotImplementedError

    def perp_bars(self, native: str, start_ms: int, end_ms: int) -> tuple[list[Bar], str]:
        """1h bars of the funding reference price (mark/oracle) where available; returns (bars, price_kind)."""
        raise NotImplementedError

    def spot_bars(self, spot_native: str, start_ms: int, end_ms: int) -> list[Bar]:
        raise ExchangeError("unsupported", f"{self.name} spot klines not implemented")

    def perp_book(self, native: str, depth=20, spec: ContractSpec | None = None) -> Book:
        raise NotImplementedError

    def spot_book(self, spot_native: str, depth=20) -> Book:
        raise ExchangeError("unsupported", f"{self.name} spot book not implemented")

    # ---- helpers ------------------------------------------------------------------------------------------
    @staticmethod
    def paginate_forward(fetch, start_ms, end_ms, step_ms, key=lambda x: x.ts, guard=2000):
        """fetch(a, b) -> items in [a, b]; walks forward until end, de-duplicating by key."""
        out, seen, a, n = [], set(), start_ms, 0
        while a < end_ms and n < guard:
            n += 1
            b = min(a + step_ms, end_ms)
            for it in fetch(a, b):
                k = key(it)
                if k not in seen and start_ms <= k <= end_ms:
                    seen.add(k)
                    out.append(it)
            a = b + 1
        return sorted(out, key=key)


def hourly_bars(rows, ts_i, o_i, h_i, l_i, c_i, v_i=None, ts_scale=1):
    out = []
    for r in rows:
        ts = int(float(r[ts_i]) * ts_scale)
        if ts > 10 ** 14:       # microsecond timestamps (Binance spot archives since 2025)
            ts //= 1000
        out.append(Bar(ts, float(r[o_i]), float(r[h_i]), float(r[l_i]), float(r[c_i]), f(r[v_i]) if v_i is not None else None))
    out.sort(key=lambda b: b.ts)
    return [b for i, b in enumerate(out) if i == 0 or b.ts != out[i - 1].ts]


def interval_from_events(events: list[FundingEvent], default=8.0) -> float:
    """Median gap between settled events, in hours (used where the venue does not publish its interval)."""
    if len(events) < 3:
        return default
    gaps = sorted((b.ts - a.ts) / HOUR_MS for a, b in zip(events, events[1:]))
    return round(gaps[len(gaps) // 2], 3)
