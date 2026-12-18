"""Leg / position bookkeeping shared by the backtester and the paper engine. Each leg is accounted separately:
fees, slippage, funding received, funding paid, borrow cost and price P&L are kept apart so that funding income is
never mixed with price-related P&L."""
from __future__ import annotations

import dataclasses as dc


@dc.dataclass
class Leg:
    exchange: str
    asset: str
    market: str                 # spot | perp
    native: str
    qty: float                  # signed base units (long > 0)
    entry_fill: float
    entry_mid: float
    margin: float = 0.0         # collateral posted (perp, and spot shorts); funding accrues here (isolated mode)
    kind: str = "linear"
    contract_size: float = 1.0
    price_ref: str = "mark"
    fees: float = 0.0
    slippage: float = 0.0
    funding_received: float = 0.0
    funding_paid: float = 0.0
    settlements: int = 0
    borrow: float = 0.0
    exit_fill: float | None = None
    exit_mid: float | None = None
    liquidated: bool = False
    liquidation_loss: float = 0.0
    open_ts: int = 0
    close_ts: int | None = None
    funding_log: list = dc.field(default_factory=list)

    @property
    def open(self):
        return self.close_ts is None

    def upnl(self, price):
        return self.qty * (price - self.entry_fill)

    def value(self, price):
        """Contribution to equity. Spot long: holdings value (cash paid at entry). Others: margin + unrealised P&L."""
        if self.market == "spot" and self.qty > 0:
            return self.qty * price
        return self.margin + self.upnl(price)

    def notional(self, price):
        return abs(self.qty) * price

    def basis_pnl(self):
        """Mid-to-mid price P&L (slippage reported separately)."""
        if self.exit_mid is None:
            return 0.0
        return self.qty * (self.exit_mid - self.entry_mid)


@dc.dataclass
class Position:
    id: str
    type: str                   # spot_perp | perp_perp
    asset: str
    legs: list
    open_ts: int
    meta: dict = dc.field(default_factory=dict)
    close_ts: int | None = None
    exit_reason: str | None = None

    @property
    def open(self):
        return self.close_ts is None

    def key(self):
        return self.meta.get("key")

    def residual_base(self):
        return sum(l.qty for l in self.legs if l.open)

    def summary(self) -> dict:
        legs = self.legs
        fr = sum(l.funding_received for l in legs)
        fp = sum(l.funding_paid for l in legs)
        fees = sum(l.fees for l in legs)
        slip = sum(l.slippage for l in legs)
        borrow = sum(l.borrow for l in legs)
        basis = sum(l.basis_pnl() for l in legs)
        liq = sum(l.liquidation_loss for l in legs)
        net = fr - fp - fees - slip - borrow + basis - liq
        notional = max((abs(l.qty) * l.entry_mid for l in legs), default=0.0)
        hold = ((self.close_ts or self.open_ts) - self.open_ts) / 3.6e6
        exp = self.meta.get("expected_hourly_edge", 0.0) * notional * hold
        return {"id": self.id, "type": self.type, "asset": self.asset,
                "legs": [f"{l.exchange}:{l.market}:{'long' if l.qty > 0 else 'short'}" for l in legs],
                "exchanges": sorted({l.exchange for l in legs}), "open_ts": self.open_ts, "close_ts": self.close_ts,
                "hold_h": hold, "notional": notional, "funding_received": fr, "funding_paid": fp, "net_funding": fr - fp,
                "fees": fees, "slippage": slip, "borrow": borrow, "basis_pnl": basis, "liquidation_loss": liq,
                "net_pnl": net, "gross_pnl": net + fees + slip + borrow, "settlements": sum(l.settlements for l in legs),
                "expected_funding": exp, "funding_forecast_error": (fr - fp) - exp,
                "liquidated_legs": sum(l.liquidated for l in legs), "exit_reason": self.exit_reason,
                "residual_base": sum(l.qty for l in legs), "entry": {k: v for k, v in self.meta.items() if k != "key"}}
