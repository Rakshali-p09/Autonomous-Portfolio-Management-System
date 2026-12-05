from decimal import Decimal as D
from portfolio_system.engine import PortfolioSimulation
from portfolio_system.metrics import max_drawdown


def test_default_scenario_covers_50_clients_and_24_months():
    result = PortfolioSimulation(seed=77).run()
    assert result.clients == 50 and result.months == 24
    assert len(result.monthly_aum) == 24
    assert result.orders_filled > 0
    assert result.post_fill_rollbacks == 0
    assert result.final_state_structural_failures == 0


def test_seed_reproducibility():
    a = PortfolioSimulation(clients=6, months=8, seed=101).run()
    b = PortfolioSimulation(clients=6, months=8, seed=101).run()
    assert a.final_aum == b.final_aum
    assert a.orders_filled == b.orders_filled
    assert a.total_notional == b.total_notional
    assert a.final_state_structural_failures == b.final_state_structural_failures
    assert a.final_policy_limit_drift_accounts == b.final_policy_limit_drift_accounts


def test_scale_scenario_completes():
    result = PortfolioSimulation(clients=500, months=24, seed=9).run()
    assert result.clients == 500 and result.orders_filled > 0
    assert result.final_state_structural_failures == 0


def test_drawdown_calculation():
    assert max_drawdown([D("100"), D("120"), D("90"), D("110")]) == D("0.25")


def test_invalid_scenario_rejected():
    import pytest
    with pytest.raises(ValueError): PortfolioSimulation(clients=0)


def test_out_of_sample_seed_panel_has_no_structural_or_policy_drift():
    for seed in (11, 23, 37, 41, 59):
        result = PortfolioSimulation(clients=50, months=24, seed=seed).run()
        assert result.orders_rejected == 0
        assert result.post_fill_rollbacks == 0
        assert result.orders_filled == result.orders_submitted
        assert result.final_state_structural_failures == 0
        assert result.final_policy_limit_drift_accounts == 0
