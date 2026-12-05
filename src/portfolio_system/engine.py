from __future__ import annotations
from copy import deepcopy
from decimal import Decimal
from time import perf_counter
from .allocation import RebalancePlanner
from .controls import ComplianceGate, RiskGate, StateAuditor
from .domain import Account, SimulationResult, ZERO
from .ledger import ExecutionLedger
from .mandates import mandate_for
from .market import SyntheticMarket
from .metrics import max_drawdown

class PortfolioSimulation:
    def __init__(self, clients: int = 50, months: int = 24, seed: int = 2026, starting_cash: Decimal = Decimal("100000")):
        if clients < 1 or months < 1 or starting_cash <= ZERO:
            raise ValueError("clients, months and starting cash must be positive")
        self.clients, self.months, self.seed = clients, months, seed
        self.starting_cash = starting_cash
        self.market = SyntheticMarket(seed)
        self.planner = RebalancePlanner()
        self.risk, self.compliance, self.auditor = RiskGate(), ComplianceGate(), StateAuditor()
        self.ledger = ExecutionLedger()
        self.accounts = [Account(f"ACCT-{i+1:04d}", mandate_for(i), starting_cash) for i in range(clients)]
        self.audit_log: list[dict[str, str | int]] = []

    def run(self) -> SimulationResult:
        started = perf_counter()
        marks = dict(self.market.marks)
        initial = self.starting_cash * self.clients
        monthly_aum: list[Decimal] = []
        submitted = filled = rejected = blocked = rollbacks = 0
        traded = ZERO
        for month in range(1, self.months + 1):
            marks = self.market.advance()
            for account in self.accounts:
                account.peak_nav = max(account.peak_nav, account.nav(marks))
                month_notional = ZERO
                for order in self.planner.propose(account, marks, month):
                    submitted += 1
                    risk_decision = self.risk.approve(account, order, marks, month_notional)
                    compliance_decision = self.compliance.inspect(account, order, marks)
                    if not risk_decision.approved or not compliance_decision.approved:
                        rejected += 1
                        if not compliance_decision.approved:
                            blocked += 1
                        self.audit_log.append({"month": month, "client": account.client_id, "order": order.order_id, "event": "rejected", "reason": risk_decision.reason if not risk_decision.approved else compliance_decision.reason})
                        continue
                    before = deepcopy(account)
                    self.ledger.apply(account, order, marks[order.asset])
                    post = self.auditor.audit(account, marks)
                    if not post.approved:
                        account.__dict__.update(before.__dict__)
                        rejected += 1
                        rollbacks += 1
                        self.audit_log.append({"month": month, "client": account.client_id, "order": order.order_id, "event": "post_fill_rollback", "reason": post.reason})
                        continue
                    notional = order.quantity * marks[order.asset]
                    month_notional += notional
                    traded += notional
                    filled += 1
                    self.audit_log.append({"month": month, "client": account.client_id, "order": order.order_id, "event": "filled", "reason": "independent_post_fill_audit_passed"})
                nav = account.nav(marks)
                account.nav_path.append(nav)
                account.peak_nav = max(account.peak_nav, nav)
            monthly_aum.append(sum((a.nav(marks) for a in self.accounts), ZERO))
        client_paths = [a.nav_path for a in self.accounts]
        worst_client_dd = max((max_drawdown(p) for p in client_paths), default=ZERO)
        structural_failures = 0
        policy_drift_accounts = 0
        for account in self.accounts:
            structural = self.auditor.audit_structure(account, marks)
            if not structural.approved:
                structural_failures += 1
            elif not self.auditor.audit(account, marks).approved:
                policy_drift_accounts += 1
        return SimulationResult(
            self.seed, self.clients, self.months, initial, monthly_aum[-1],
            monthly_aum, submitted, filled, rejected, blocked, rollbacks,
            traded, worst_client_dd, perf_counter() - started,
            structural_failures, policy_drift_accounts,
        )
