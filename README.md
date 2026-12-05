# Autonomous Portfolio Management System

**Yubi Engineering Campus Challenge — Problem Statement 5**

A deterministic, multi-agent portfolio simulator that manages 50 client mandates over 24 monthly periods. Each account is rebalanced independently. Orders pass separate risk and suitability gates, are applied through an idempotent ledger, and are checked by a post-fill state auditor.

## Run

Requires Python 3.11 or 3.12. No runtime third-party packages are required.

```bash
make run
```

The command runs the standard 50-account, 24-month scenario. For tests and quantitative experiments:

```bash
python -m pip install -e '.[test]'
make test
make benchmark
```

Container execution:

```bash
docker build -t yubi-portfolio .
docker run --rm yubi-portfolio
```

## Architecture

- `market.py`: seeded synthetic monthly price process with asset-specific drift and volatility plus a shared market shock.
- `mandates.py`: deterministic client risk cohorts with permitted instruments, target weights, cash floors, concentration ceilings, turnover limits and drawdown buy halts.
- `allocation.py`: target-weight rebalance planner with a tolerance band and sell-before-buy ordering.
- `controls.py`: independent risk, compliance and post-fill state checks. Each gate returns a reason code for auditability.
- `ledger.py`: atomic cash/units updates and duplicate-order protection.
- `engine.py`: monthly orchestration across accounts, event audit trail and aggregate AUM tracking.
- `metrics.py`: drawdown, annualized volatility and zero-risk-free-rate Sharpe calculations.

## Controls and assumptions

The simulator uses Decimal for account values and quantities. The market process uses a seeded pseudo-random generator and converts generated returns to Decimal marks. All accounts have segregated ledgers. Rejected orders do not mutate the ledger. A post-fill audit failure restores the pre-fill account snapshot and records a rollback. `executed_compliance_breaches` is reported as zero only when no invalid fill survives; post-fill rollback counts remain separately visible.

The model is a research simulation, not a production trading system. It uses synthetic prices, monthly rebalancing, fractional units and immediate fills. It excludes fees, taxes, slippage, market impact, settlement, corporate actions and external cash flows. Risk parameters are illustrative and must be calibrated before any real deployment.
