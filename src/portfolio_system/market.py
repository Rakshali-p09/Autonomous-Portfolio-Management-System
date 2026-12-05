from __future__ import annotations
import random
from decimal import Decimal

ASSET_PARAMETERS = {
    "EQUITY_INDEX": (0.0060, 0.035),
    "GOVERNMENT_BOND": (0.0025, 0.010),
    "GOLD": (0.0035, 0.022),
}

class SyntheticMarket:
    """Seeded geometric-return market; each month is generated, never looked up."""
    def __init__(self, seed: int):
        self._rng = random.Random(seed)
        self.marks = {asset: Decimal("100") for asset in ASSET_PARAMETERS}
        self.history = {asset: [price] for asset, price in self.marks.items()}

    def advance(self) -> dict[str, Decimal]:
        common = self._rng.gauss(0.0, 0.006)
        for asset, (drift, volatility) in ASSET_PARAMETERS.items():
            shock = self._rng.gauss(0.0, volatility)
            gross = max(0.50, 1.0 + drift + common + shock)
            self.marks[asset] = (self.marks[asset] * Decimal(str(gross))).quantize(Decimal("0.0001"))
            self.history[asset].append(self.marks[asset])
        return dict(self.marks)
