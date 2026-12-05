from decimal import Decimal as D

from portfolio_system.allocation import RebalancePlanner
from portfolio_system.controls import ComplianceGate, RiskGate, StateAuditor
from portfolio_system.domain import Account
from portfolio_system.ledger import ExecutionLedger
from portfolio_system.mandates import mandate_for


def test_sudden_equity_rally_triggers_concentration_and_cash_remediation():
    """A discontinuous repricing must not leave the account outside hard limits."""
    mandate = mandate_for(1)
    account = Account(
        "SHOCK-001",
        mandate,
        D("10000"),
        {
            "EQUITY_INDEX": D("650"),
            "GOVERNMENT_BOND": D("200"),
            "GOLD": D("50"),
        },
    )
    marks = {
        "EQUITY_INDEX": D("150"),
        "GOVERNMENT_BOND": D("90"),
        "GOLD": D("110"),
    }
    auditor = StateAuditor()
    planner = RebalancePlanner()
    risk = RiskGate()
    compliance = ComplianceGate()
    ledger = ExecutionLedger()

    # The shock creates both a cash-floor shortfall and an equity concentration breach.
    assert not auditor.audit(account, marks).approved
    orders = planner.propose(account, marks, month=1)
    assert orders
    assert [order.side for order in orders] == sorted(
        [order.side for order in orders], key=lambda side: 0 if side == "SELL" else 1
    )
    assert any(order.side == "SELL" and order.asset == "EQUITY_INDEX" for order in orders)

    month_notional = D("0")
    for order in orders:
        assert risk.approve(account, order, marks, month_notional).approved
        assert compliance.inspect(account, order, marks).approved
        before = Account(
            account.client_id,
            account.mandate,
            account.cash,
            dict(account.positions),
            account.peak_nav,
            list(account.nav_path),
            set(account.executed_ids),
        )
        ledger.apply(account, order, marks[order.asset])
        decision = auditor.audit_transition(before, account, marks)
        assert decision.approved, decision.reason
        month_notional += order.quantity * marks[order.asset]

    assert auditor.audit(account, marks).approved
    assert account.cash / account.nav(marks) >= mandate.cash_floor
    assert max(account.weights(marks).values()) <= mandate.asset_ceiling


def test_market_crash_marks_remain_structurally_valid_and_positive():
    """Large negative repricing must remain auditable and never create invalid marks."""
    mandate = mandate_for(2)
    account = Account(
        "SHOCK-002",
        mandate,
        D("15000"),
        {
            "EQUITY_INDEX": D("500"),
            "GOVERNMENT_BOND": D("150"),
            "GOLD": D("100"),
        },
    )
    crash_marks = {
        "EQUITY_INDEX": D("50"),
        "GOVERNMENT_BOND": D("80"),
        "GOLD": D("75"),
    }
    auditor = StateAuditor()
    assert auditor.audit_structure(account, crash_marks).approved
    assert all(mark > 0 for mark in crash_marks.values())
    assert account.nav(crash_marks) > 0
