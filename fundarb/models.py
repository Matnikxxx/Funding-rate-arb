"""Plain data records shared by every module. All timestamps are UTC epoch milliseconds."""
from __future__ import annotations

import dataclasses as dc
import time

HOUR_MS = 3_600_000
DAY_MS = 24 * HOUR_MS

# Provenance labels. Every stored row carries one. Only EXCHANGE data may be called "historical market data".
EXCHANGE = "exchange_api"          # downloaded from the exchange (REST or its official archive)
RECONSTRUCTED = "reconstructed"    # derived from exchange data by a documented rule (e.g. grid-derived next settlement)
SIMULATED = "simulated"            # produced by our simulators (paper fills, backtest fills)
SYNTHETIC = "synthetic"            # generated for tests / engine verification only, never real market history


def now_ms() -> int:
    return int(time.time() * 1000)


@dc.dataclass
class ContractSpec:
    """One perpetual contract. kind: linear (contract_size = base units per contract, P&L in quote) or
    inverse (contract_size = quote/USD face value per contract, P&L in base coin)."""
    exchange: str
    native: str                     # exchange's own symbol, e.g. BTCUSDT, BTC-USDT-SWAP, BTC
    asset: str                      # normalised base asset, e.g. BTC (XBT -> BTC)
    quote: str                      # USDT / USDC / USD
    settle: str                     # settlement / margin currency
    kind: str = "linear"
    contract_size: float = 1.0
    funding_interval_h: float = 8.0
    funding_cap: float | None = None
    funding_floor: float | None = None
    price_ref: str = "mark"         # price used for funding notional: mark | oracle
    lot: float | None = None        # minimum quantity step, in contracts
    tick: float | None = None
    max_leverage: float | None = None
    mmr: float | None = None        # base-tier maintenance margin rate, when the exchange publishes it
    active: bool = True
    spot_native: str | None = None  # matching spot market on the same exchange, if any

    @property
    def key(self) -> str:
        return f"{self.exchange}:{self.native}"


@dc.dataclass
class FundingSnapshot:
    """Live funding state for one contract at fetch time.
    rate_kind: 'predicted' (estimate for the NEXT settlement, still moving), 'current_period' (rate that will settle at
    next_funding_ts, may still change until then), 'last_settled' (already paid). Projected rates are never income."""
    exchange: str
    native: str
    asset: str
    quote: str
    ts: int
    rate: float | None
    rate_kind: str
    interval_h: float
    next_funding_ts: int | None = None
    next_ts_source: str = EXCHANGE   # EXCHANGE or RECONSTRUCTED (grid-derived)
    next_rate: float | None = None   # a second-period projection, where the exchange publishes one
    mark: float | None = None
    index: float | None = None
    oracle: float | None = None
    bid: float | None = None
    ask: float | None = None
    open_interest_usd: float | None = None
    volume_24h_usd: float | None = None
    cap: float | None = None
    floor: float | None = None
    latency_ms: float | None = None

    @property
    def mid(self):
        return (self.bid + self.ask) / 2 if self.bid and self.ask else self.mark

    @property
    def spread_bps(self):
        return (self.ask / self.bid - 1) * 1e4 if self.bid and self.ask else None

    @property
    def basis_bps(self):
        return (self.mark / self.index - 1) * 1e4 if self.mark and self.index else None


@dc.dataclass
class FundingEvent:
    """A SETTLED funding rate (already paid between longs and shorts)."""
    exchange: str
    native: str
    ts: int
    rate: float
    interval_h: float | None = None
    mark: float | None = None
    source: str = EXCHANGE


@dc.dataclass
class Bar:
    ts: int          # bar OPEN time
    open: float
    high: float
    low: float
    close: float
    volume: float | None = None   # quote volume where known


@dc.dataclass
class Book:
    exchange: str
    native: str
    bids: list            # [(price, size_base)] best first
    asks: list
    ts: int
