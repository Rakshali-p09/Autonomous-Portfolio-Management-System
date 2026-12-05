from decimal import Decimal as D
from portfolio_system.controls import ComplianceGate, RiskGate, StateAuditor
from portfolio_system.domain import Account, Order
from portfolio_system.mandates import mandate_for

MARKS = {"EQUITY_INDEX": D("100"), "GOVERNMENT_BOND": D("100"), "GOLD": D("100")}


def account():
    return Account("ACCT-0001", mandate_for(1), D("100000"))


def order(**changes):
    data = dict(order_id="o-1", client_id="ACCT-0001", asset="EQUITY_INDEX", side="BUY", quantity=D("100"), limit_price=D("100"), month=1)
    data.update(changes)
    return Order(**data)


def test_authorized_buy_passes_independent_gates():
    a = account(); o = order()
    assert RiskGate().approve(a, o, MARKS, D("0")).approved
    assert ComplianceGate().inspect(a, o, MARKS).approved


def test_wrong_client_is_rejected():
    assert not ComplianceGate().inspect(account(), order(client_id="other"), MARKS).approved


def test_prohibited_asset_is_rejected():
    assert not ComplianceGate().inspect(account(), order(asset="PENNY_STOCK"), MARKS).approved


def test_nonfinite_quantity_fails_closed():
    assert not RiskGate().approve(account(), order(quantity=D("NaN")), MARKS, D("0")).approved


def test_stale_mark_rejected():
    assert not RiskGate().approve(account(), order(limit_price=D("99")), MARKS, D("0")).approved


def test_cash_reserve_is_enforced():
    a = account(); o = order(quantity=D("920"))
    assert RiskGate().approve(a, o, MARKS, D("0")).reason == "CASH_RESERVE"


def test_sell_cannot_exceed_units():
    a = account(); o = order(side="SELL", quantity=D("1"))
    assert not RiskGate().approve(a, o, MARKS, D("0")).approved


def test_duplicate_order_id_rejected():
    a = account(); a.executed_ids.add("o-1")
    assert RiskGate().approve(a, order(), MARKS, D("0")).reason == "DUPLICATE_ORDER"


def test_missing_mark_fails_closed():
    marks = dict(MARKS); del marks["GOLD"]
    assert not StateAuditor().audit(account(), marks).approved


def test_negative_cash_fails_audit():
    a = account(); a.cash = D("-1")
    assert not StateAuditor().audit(a, MARKS).approved


def test_mandate_rejects_overallocated_weights():
    from portfolio_system.domain import Mandate
    import pytest
    m = Mandate("bad", frozenset({"A"}), {"A": D("0.99")}, D("0.10"))
    with pytest.raises(ValueError): m.validate()


def test_concentration_ceiling_is_enforced():
    a = account(); o = order(quantity=D("700"))
    assert RiskGate().approve(a, o, MARKS, D("0")).reason == "CONCENTRATION_LIMIT"


def test_turnover_ceiling_is_enforced():
    a = account(); o = order(quantity=D("10"))
    assert RiskGate().approve(a, o, MARKS, D("100000")).reason == "TURNOVER_LIMIT"


def test_drawdown_halts_additional_buys():
    a = account(); a.peak_nav = D("130000")
    assert RiskGate().approve(a, order(), MARKS, D("0")).reason == "DRAWDOWN_BUY_HALT"


def test_auditor_enforces_cash_floor():
    a = account(); a.cash = D("5000"); a.positions["EQUITY_INDEX"] = D("950")
    assert StateAuditor().audit(a, MARKS).reason == "POST_FILL_CASH_FLOOR"


def test_auditor_allows_intermediate_risk_reducing_sell():
    before = account()
    before.cash = D("5000")
    before.positions["EQUITY_INDEX"] = D("950")
    after = Account(before.client_id, before.mandate, D("15000"), {"EQUITY_INDEX": D("850")})
    decision = StateAuditor().audit_transition(before, after, MARKS)
    assert decision.approved
    assert decision.reason == "RISK_REDUCING_TRANSITION"


def test_auditor_rejects_transition_that_worsens_existing_drift():
    before = account()
    before.cash = D("5000")
    before.positions["EQUITY_INDEX"] = D("950")
    after = Account(before.client_id, before.mandate, D("4000"), {"EQUITY_INDEX": D("960")})
    decision = StateAuditor().audit_transition(before, after, MARKS)
    assert not decision.approved


def test_ledger_is_idempotent():
    from portfolio_system.ledger import ExecutionLedger
    import pytest
    a = account(); o = order(quantity=D("10")); ledger = ExecutionLedger()
    ledger.apply(a, o, MARKS[o.asset])
    with pytest.raises(ValueError): ledger.apply(a, o, MARKS[o.asset])
    assert a.cash == D("99000") and a.positions["EQUITY_INDEX"] == D("10")
