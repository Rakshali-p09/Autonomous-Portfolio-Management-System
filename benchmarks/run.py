import json, platform, statistics, sys
from pathlib import Path

# Allow direct execution from the repository checkout without requiring
# callers to set PYTHONPATH or install the package in editable mode.
SRC_DIR = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC_DIR))

from portfolio_system.engine import PortfolioSimulation
from portfolio_system.metrics import max_drawdown, return_statistics

def run_case(clients, months, seeds):
    rows = []
    for seed in seeds:
        result = PortfolioSimulation(clients, months, seed).run()
        rows.append({
            "seed": seed,
            "runtime_seconds": result.runtime_seconds,
            "initial_aum": float(result.initial_aum),
            "final_aum": float(result.final_aum),
            "fills": result.orders_filled,
            "rejections": result.orders_rejected,
            "compliance_blocks": result.compliance_blocks,
            "post_fill_rollbacks": result.post_fill_rollbacks,
            "final_state_structural_failures": result.final_state_structural_failures,
            "final_policy_limit_drift_accounts": result.final_policy_limit_drift_accounts,
            "turnover_multiple": float(result.total_notional / result.initial_aum),
            "max_drawdown": float(max_drawdown([result.initial_aum, *result.monthly_aum])),
            **return_statistics([result.initial_aum, *result.monthly_aum]),
        })
    return {
        "clients": clients,
        "months": months,
        "runs": rows,
        "mean_runtime_seconds": statistics.mean(x["runtime_seconds"] for x in rows),
    }

if __name__ == "__main__":
    report = {
        "python": sys.version,
        "platform": platform.platform(),
        "base": run_case(50, 24, [11, 23, 37, 41, 59]),
        "scale_10x": run_case(500, 24, [11, 23]),
    }
    print(json.dumps(report, indent=2))
