# Autonomous Portfolio Management System

**Yubi Engineering Campus Challenge — Problem Statement 5**

A deterministic, multi-agent portfolio simulator that manages 50 client mandates over 24 monthly periods. Each account is rebalanced independently. Orders pass separate risk and suitability gates, are applied through an idempotent ledger, and are checked by a post-fill state auditor.

## Run locally

### Requirements

- Python 3.11 or 3.12 (the CI matrix tests both versions).
- Git, to clone the repository.
- No runtime third-party Python packages are required. The test extra installs the pinned pytest dependency.
- Docker is optional; it is only needed for the container workflow.

### 1. Clone the repository

```bash
git clone https://github.com/Rakshali-p09/Autonomous-Portfolio-Management-System.git
cd Autonomous-Portfolio-Management-System
```

### 2. Create and activate a virtual environment

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal, then activate again. You can also use Python 3.11 by replacing `-3.12` with `-3.11`.

**macOS / Linux**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Use `python3.11` instead if that is the Python version installed on your machine.

### 3. Install the project and test dependencies

Run this from the repository root, with the virtual environment activated:

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
```

The project pins its build backend and pytest test dependency in `pyproject.toml`. The simulator itself has no third-party runtime dependencies.

### 4. Run the standard simulation

```bash
python -m portfolio_system --clients 50 --months 24 --seed 2026
```

The command prints the simulation summary, including AUM, order outcomes, compliance blocks, rollbacks, policy drift, turnover and risk metrics.

### 5. Run tests and benchmarks

```bash
python -m pytest -q
python benchmarks/run.py
```

The test suite includes adversarial market-repricing cases: a sudden equity rally that creates simultaneous cash-reserve and concentration breaches, and a severe market selloff. The benchmark script runs the documented multi-seed 50-client and 500-client scenarios. Runtime varies by operating system and hardware; financial results are deterministic for a given seed and configuration.

### Optional: use Make

On macOS/Linux, or Windows with GNU Make installed, the following shortcuts are available:

```bash
make run
make test
make benchmark
```

### Optional: run with Docker

With Docker installed and the Docker daemon running:

```bash
docker build -t yubi-portfolio .
docker run --rm yubi-portfolio
```

The image uses Python 3.12 and runs the default 50-client, 24-month simulation.

## Architecture

- `market.py`: seeded synthetic monthly price process with asset-specific drift and volatility plus a shared market shock.
- `mandates.py`: deterministic client risk cohorts with permitted instruments, target weights, cash floors, concentration ceilings, turnover limits and drawdown buy halts.
- `allocation.py`: target-weight rebalance planner with an ordinary tolerance band. Hard concentration-limit breaches override that band and trigger risk-reducing sells; cash-reserve shortfalls are restored through deterministic sells. Sells are planned before buys.
- `controls.py`: independent risk, compliance and state-transition checks. The transition auditor permits intermediate fills that reduce an existing policy violation, but rejects transitions that worsen cash-floor or concentration breaches. Each gate returns a reason code for auditability.
- `ledger.py`: atomic cash/units updates and duplicate-order protection.
- `engine.py`: monthly orchestration across accounts, event audit trail and aggregate AUM tracking.
- `metrics.py`: drawdown, annualized volatility and zero-risk-free-rate Sharpe calculations.

## Controls and assumptions

The simulator uses Decimal for account values and quantities. The market process uses a seeded pseudo-random generator and converts generated returns to Decimal marks. All accounts have segregated ledgers. Rejected orders do not mutate the ledger. A post-fill audit failure restores the pre-fill account snapshot and records a rollback. Structural validity and policy-limit compliance are audited separately. `executed_compliance_breaches` is reported as zero only when no invalid fill survives; post-fill rollback counts remain separately visible.

The model is a research simulation, not a production trading system. It uses synthetic prices, monthly rebalancing, fractional units and immediate fills. It excludes fees, taxes, slippage, market impact, settlement, corporate actions and external cash flows. Risk parameters are illustrative and must be calibrated before any real deployment.
