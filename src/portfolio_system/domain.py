from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Mapping

ZERO = Decimal("0")
ONE = Decimal("1")

@dataclass(frozen=True)
class Mandate:
    name: str
    permitted_assets: frozenset[str]
    target_weights: Mapping[str, Decimal]
    cash_floor: Decimal = Decimal("0.05")
    asset_ceiling: Decimal = Decimal("0.70")
    monthly_turnover_limit: Decimal = Decimal("1.00")
    drawdown_buy_halt: Decimal = Decimal("0.20")

    def validate(self) -> None:
        if not self.permitted_assets or set(self.target_weights) - self.permitted_assets:
            raise ValueError("Mandate assets and target weights are inconsistent")
        if any(not w.is_finite() or w < ZERO for w in self.target_weights.values()):
            raise ValueError("Target weights must be finite and non-negative")
        if sum(self.target_weights.values(), ZERO) + self.cash_floor > ONE:
            raise ValueError("Target weights leave insufficient mandatory cash")
        if not (ZERO <= self.cash_floor < ONE and ZERO < self.asset_ceiling <= ONE):
            raise ValueError("Invalid cash floor or asset ceiling")
        if not (ZERO < self.monthly_turnover_limit <= Decimal("2")):
            raise ValueError("Invalid turnover limit")

@dataclass
class Account:
    client_id: str
    mandate: Mandate
    cash: Decimal
    positions: dict[str, Decimal] = field(default_factory=dict)
    peak_nav: Decimal = ZERO
    nav_path: list[Decimal] = field(default_factory=list)
    executed_ids: set[str] = field(default_factory=set)

    def nav(self, marks: Mapping[str, Decimal]) -> Decimal:
        return self.cash + sum((qty * marks[a] for a, qty in self.positions.items()), ZERO)

    def weights(self, marks: Mapping[str, Decimal]) -> dict[str, Decimal]:
        value = self.nav(marks)
        if value <= ZERO:
            raise ValueError("Portfolio NAV must be positive")
        return {a: self.positions.get(a, ZERO) * marks[a] / value for a in self.mandate.permitted_assets}

@dataclass(frozen=True)
class Order:
    order_id: str
    client_id: str
    asset: str
    side: str
    quantity: Decimal
    limit_price: Decimal
    month: int

@dataclass(frozen=True)
class Decision:
    approved: bool
    reason: str

@dataclass
class SimulationResult:
    seed: int
    clients: int
    months: int
    initial_aum: Decimal
    final_aum: Decimal
    monthly_aum: list[Decimal]
    orders_submitted: int
    orders_filled: int
    orders_rejected: int
    compliance_blocks: int
    post_fill_rollbacks: int
    total_notional: Decimal
    max_drawdown: Decimal
    runtime_seconds: float = 0.0
    final_state_structural_failures: int = 0
    final_policy_limit_drift_accounts: int = 0
