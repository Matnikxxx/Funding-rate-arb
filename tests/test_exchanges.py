"""MOCKED exchange tests: parsers run on recorded-shape payloads; no network. Real connectivity is tested separately by
`python -m fundarb connectivity` (results/connectivity.json, mocked=false)."""
import io
import zipfile

import pytest
import requests

from fundarb.exchanges import ADAPTERS, fees, ws
from fundarb.exchanges.base import ExchangeError, Http, interval_from_events
from fundarb.exchanges.binance import Binance
from fundarb.exchanges.bitget import Bitget
from fundarb.exchanges.bybit import Bybit
from fundarb.exchanges.gate import Gate
from fundarb.exchanges.hyperliquid import Hyperliquid
from fundarb.exchanges.kraken import Kraken
from fundarb.exchanges.kucoin import KuCoin
from fundarb.exchanges.okx import OKX
from fundarb.models import HOUR_MS, FundingEvent


def test_registry_has_all_adapters():
    assert set(ADAPTERS) == {"binance", "bybit", "okx", "hyperliquid", "gate", "bitget", "kucoin", "kraken"}
    assert fees("binance")["perp"]["taker"] == 0.0005
    assert fees("binance", {"fees": {"binance": {"perp": {"taker": 0.0004}}}})["perp"]["taker"] == 0.0004


def test_binance_parsers():
    ex = {"symbols": [{"symbol": "BTCUSDT", "contractType": "PERPETUAL", "baseAsset": "BTC", "quoteAsset": "USDT", "marginAsset": "USDT",
                       "status": "TRADING", "maintMarginPercent": "2.5", "filters": [{"filterType": "LOT_SIZE", "stepSize": "0.001"},
                                                                                     {"filterType": "PRICE_FILTER", "tickSize": "0.10"}]},
                      {"symbol": "BTCUSDT_250328", "contractType": "CURRENT_QUARTER", "baseAsset": "BTC", "quoteAsset": "USDT", "filters": []},
                      {"symbol": "XYZUSDT", "contractType": "PERPETUAL", "baseAsset": "XYZ", "quoteAsset": "USDT", "status": "TRADING", "filters": []}]}
    fi = [{"symbol": "XYZUSDT", "adjustedFundingRateCap": "0.02", "adjustedFundingRateFloor": "-0.02", "fundingIntervalHours": 4}]
    specs = Binance.parse_contracts(ex, fi, {"BTCUSDT"})
    assert [s.native for s in specs] == ["BTCUSDT", "XYZUSDT"]
    btc, xyz = specs
    assert btc.funding_interval_h == 8 and btc.lot == 0.001 and btc.spot_native == "BTCUSDT"
    assert xyz.funding_interval_h == 4 and xyz.funding_cap == 0.02 and xyz.spot_native is None
    snaps = Binance.parse_snapshots([{"symbol": "BTCUSDT", "markPrice": "60000", "indexPrice": "59990", "lastFundingRate": "0.0001",
                                      "nextFundingTime": 1700000000000, "time": 1699999999000}],
                                    [{"symbol": "BTCUSDT", "bidPrice": "59999", "askPrice": "60001"}], [{"symbol": "BTCUSDT", "quoteVolume": "1e9"}],
                                    {"BTCUSDT": btc})
    s = snaps[0]
    assert s.rate == 0.0001 and s.rate_kind == "predicted" and s.next_funding_ts == 1700000000000
    assert s.basis_bps == pytest.approx((60000 / 59990 - 1) * 1e4) and s.spread_bps > 0
    ev = Binance.parse_history([{"symbol": "BTCUSDT", "fundingTime": 1, "fundingRate": "-0.0002", "markPrice": "1"}], "BTCUSDT")
    assert ev[0].rate == -0.0002
    vis = Binance.parse_vision_funding("calc_time,funding_interval_hours,last_funding_rate\n1700000000000,8,0.0001\n", "BTCUSDT")
    assert vis[0].interval_h == 8 and vis[0].rate == 0.0001
    bars = Binance.parse_klines([[1735689600000000, "1", "2", "0.5", "1.5", "0", 0, "100"]])     # microsecond archive ts
    assert bars[0].ts == 1735689600000 and bars[0].volume == 100


def test_bybit_parsers_interval_minutes():
    specs = Bybit.parse_contracts([{"symbol": "ETHUSDT", "contractType": "LinearPerpetual", "status": "Trading", "baseCoin": "ETH", "quoteCoin": "USDT",
                                    "settleCoin": "USDT", "fundingInterval": 240, "lotSizeFilter": {"qtyStep": "0.01"}, "priceFilter": {"tickSize": "0.01"},
                                    "upperFundingRate": "0.005", "lowerFundingRate": "-0.005"}], {"ETHUSDT"})
    assert specs[0].funding_interval_h == 4 and specs[0].funding_cap == 0.005
    s = Bybit.parse_snapshots([{"symbol": "ETHUSDT", "fundingRate": "0.0002", "nextFundingTime": "1700000000000", "markPrice": "3000",
                                "indexPrice": "2999", "bid1Price": "2999.9", "ask1Price": "3000.1", "openInterestValue": "1e8", "turnover24h": "2e9"}],
                              {"ETHUSDT": specs[0]}, 5)[0]
    assert s.next_funding_ts == 1700000000000 and s.open_interest_usd == 1e8
    h = Bybit.parse_history([{"fundingRate": "0.0001", "fundingRateTimestamp": "20"}, {"fundingRate": "0.0002", "fundingRateTimestamp": "10"}], "ETHUSDT")
    assert [e.ts for e in h] == [10, 20]


def test_okx_linear_and_inverse_and_interval_from_times():
    specs = OKX.parse_contracts([{"instId": "BTC-USDT-SWAP", "uly": "BTC-USDT", "ctType": "linear", "ctVal": "0.01", "settleCcy": "USDT", "lotSz": "1", "tickSz": "0.1", "lever": "100", "state": "live"},
                                 {"instId": "BTC-USD-SWAP", "uly": "BTC-USD", "ctType": "inverse", "ctVal": "100", "settleCcy": "BTC", "lotSz": "1", "tickSz": "0.1", "lever": "100", "state": "live"}],
                                {"BTC-USDT"})
    lin, inv = specs
    assert lin.kind == "linear" and lin.contract_size == 0.01 and lin.spot_native == "BTC-USDT"
    assert inv.kind == "inverse" and inv.contract_size == 100 and inv.settle == "BTC"
    s = OKX.parse_funding({"fundingRate": "0.0001", "fundingTime": str(8 * HOUR_MS), "nextFundingTime": str(12 * HOUR_MS),
                           "maxFundingRate": "0.0075", "minFundingRate": "-0.0075"}, lin, 1)
    assert s.interval_h == 4 and s.rate_kind == "current_period" and s.cap == 0.0075 and s.next_funding_ts == 8 * HOUR_MS
    h = OKX.parse_history([{"fundingRate": "0.0001", "realizedRate": "0.00009", "fundingTime": "5"}], "BTC-USDT-SWAP")
    assert h[0].rate == 0.00009                      # realised (actually settled) rate preferred


def test_hyperliquid_hourly_oracle_based():
    meta = [{"universe": [{"name": "BTC", "szDecimals": 5, "maxLeverage": 40}, {"name": "OLD", "szDecimals": 0, "isDelisted": True}]},
            [{"funding": "0.0000125", "markPx": "60000", "oraclePx": "60010", "openInterest": "100", "dayNtlVlm": "1e9", "impactPxs": ["59999", "60001"]},
             {"funding": "0", "markPx": "1", "oraclePx": "1", "openInterest": "0", "dayNtlVlm": "0"}]]
    specs, ctx = Hyperliquid.parse_meta(meta)
    assert specs[0].funding_interval_h == 1 and specs[0].price_ref == "oracle" and specs[0].lot == 1e-5 and not specs[1].active
    s = Hyperliquid.parse_snapshots(specs, ctx, 3 * HOUR_MS + 5)[0]
    assert s.next_funding_ts == 4 * HOUR_MS and s.next_ts_source == "reconstructed" and s.oracle == 60010
    assert Hyperliquid.parse_history([{"coin": "BTC", "fundingRate": "0.00001", "time": 7}], "BTC")[0].interval_h == 1.0


def test_gate_bitget_kucoin_kraken_parsers():
    g = Gate.parse_contracts([{"name": "BTC_USDT", "quanto_multiplier": "0.0001", "funding_interval": 28800, "funding_cap_ratio": "0.75", "funding_rate_limit": "0.003",
                               "order_price_round": "0.1", "leverage_max": "100", "maintenance_rate": "0.004"}], {"BTC_USDT"})[0]
    assert g.contract_size == 0.0001 and g.funding_interval_h == 8 and g.funding_floor == -0.003
    gs = Gate.parse_snapshots([{"name": "BTC_USDT", "funding_rate": "0.0001", "funding_next_apply": 1700000000, "mark_price": "60000", "index_price": "60001"}],
                              [{"contract": "BTC_USDT", "highest_bid": "59999", "lowest_ask": "60001", "total_size": "1000", "volume_24h_quote": "5e8"}], {"BTC_USDT": g}, 1)[0]
    assert gs.next_funding_ts == 1700000000000 and gs.open_interest_usd == pytest.approx(1000 * 0.0001 * 60000)
    assert Gate.parse_history([{"t": 10, "r": "0.0001"}], "BTC_USDT")[0].ts == 10_000
    b = Bitget.parse_contracts([{"symbol": "BTCUSDT", "baseCoin": "BTC", "quoteCoin": "USDT", "sizeMultiplier": "0.001", "fundInterval": "8", "maxLever": "125"}], None)[0]
    bs = Bitget.parse_snapshots([{"symbol": "BTCUSDT", "fundingRate": "0.0001", "markPrice": "60000", "indexPrice": "60000", "bidPr": "1", "askPr": "2", "ts": str(HOUR_MS)}], {"BTCUSDT": b}, 0)[0]
    assert bs.next_ts_source == "reconstructed" and bs.next_funding_ts == 8 * HOUR_MS
    k = KuCoin.parse_contracts([{"symbol": "XBTUSDTM", "baseCurrency": "XBT", "quoteCurrency": "USDT", "settleCurrency": "USDT", "multiplier": 0.001,
                                 "fundingRateGranularity": 28800000, "lotSize": 1, "status": "Open", "isInverse": False},
                                {"symbol": "XBTUSDM", "baseCurrency": "XBT", "quoteCurrency": "USD", "multiplier": -1, "isInverse": True}])
    assert len(k) == 1 and k[0].asset == "BTC" and k[0].spot_native == "BTC-USDT" and k[0].funding_interval_h == 8
    ks = KuCoin.parse_snapshots([{"symbol": "XBTUSDTM", "fundingFeeRate": 0.0001, "predictedFundingFeeRate": 0.0002, "nextFundingRateTime": 1000,
                                  "markPrice": 60000, "openInterest": "5000"}], {"XBTUSDTM": k[0]}, 50)[0]
    assert ks.next_funding_ts == 1050 and ks.next_rate == 0.0002
    ksp, kss = Kraken.parse_tickers([{"symbol": "PF_XBTUSD", "fundingRate": 6.0, "fundingRatePrediction": 3.0, "markPrice": 60000, "indexPrice": 60000},
                                     {"symbol": "PI_XBTUSD", "fundingRate": 1.0}], 0)
    assert len(ksp) == 1 and ksp[0].asset == "BTC" and kss[0].rate == pytest.approx(0.0001)      # absolute USD -> relative
    kh = Kraken.parse_history([{"timestamp": "2024-01-01T00:00:00.000Z", "fundingRate": 6, "relativeFundingRate": 0.0001}], "PF_XBTUSD")
    assert kh[0].ts == 1704067200000 and kh[0].rate == 0.0001


def test_ws_parsers():
    from fundarb.models import ContractSpec
    sp = ContractSpec("binance", "BTCUSDT", "BTC", "USDT", "USDT")
    s = ws.parse_binance({"data": {"e": "markPriceUpdate", "E": 5, "s": "BTCUSDT", "p": "60000", "i": "59990", "r": "0.0001", "T": 8}}, {"BTCUSDT": sp})
    assert s[0].rate == 0.0001 and s[0].next_funding_ts == 8
    cache = {}
    ws.parse_bybit({"topic": "tickers.BTCUSDT", "ts": 1, "data": {"symbol": "BTCUSDT", "fundingRate": "0.0002", "markPrice": "1"}}, {"BTCUSDT": sp}, cache)
    s2 = ws.parse_bybit({"topic": "tickers.BTCUSDT", "ts": 2, "data": {"symbol": "BTCUSDT", "markPrice": "2"}}, {"BTCUSDT": sp}, cache)
    assert s2[0].rate == 0.0002 and s2[0].mark == 2              # delta merged into snapshot
    o = ws.parse_okx({"arg": {"channel": "funding-rate"}, "data": [{"instId": "BTCUSDT", "fundingRate": "0.0001", "fundingTime": str(8 * HOUR_MS), "nextFundingTime": str(16 * HOUR_MS)}]},
                     {"BTCUSDT": sp})
    assert o[0].interval_h == 8
    assert ws.parse_hyperliquid({"channel": "other"}, {}) == []


class FakeResp:
    def __init__(self, code, payload=None, text=""):
        self.status_code, self._p, self.text = code, payload, text

    def json(self):
        if self._p is None:
            raise ValueError("no json")
        return self._p


class FakeSession:
    def __init__(self, responses):
        self.responses, self.headers, self.calls = list(responses), {}, 0

    def request(self, *a, **k):
        self.calls += 1
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def test_http_retries_and_classifies():
    s = FakeSession([requests.ConnectionError("boom"), FakeResp(429), FakeResp(200, {"ok": 1})])
    h = Http("https://x", session=s, sleep=lambda x: None, min_interval_s=0)
    assert h.get("/a") == {"ok": 1} and s.calls == 3 and h.errors == {"network": 1, "rate_limit": 1}
    with pytest.raises(ExchangeError) as e:
        Http("https://x", session=FakeSession([FakeResp(451, text="restricted location")]), sleep=lambda x: None, min_interval_s=0).get("/b")
    assert e.value.category == "geo_blocked"
    with pytest.raises(ExchangeError) as e:
        Http("https://x", session=FakeSession([FakeResp(400, text="bad")]), sleep=lambda x: None, min_interval_s=0).get("/c")
    assert e.value.category == "http"


def test_binance_falls_back_to_official_archive_when_geoblocked():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("f.csv", "calc_time,funding_interval_hours,last_funding_rate\n1704067200000,8,0.0001\n1704096000000,8,0.0002\n")

    class S(FakeSession):
        def get(self, url, timeout=None):
            return type("R", (), {"status_code": 200 if "2024-01" in url else 404, "content": buf.getvalue()})()
    sess = S([FakeResp(451, text="restricted")])
    b = Binance(Http("https://fapi", session=sess, sleep=lambda x: None, min_interval_s=0))
    ev = b.funding_history("BTCUSDT", 1704067200000 - 1, 1704100000000)
    assert [e.rate for e in ev] == [0.0001, 0.0002]


def test_interval_from_events():
    ev = [FundingEvent("x", "y", i * 4 * HOUR_MS, 0.0) for i in range(6)]
    assert interval_from_events(ev) == 4
