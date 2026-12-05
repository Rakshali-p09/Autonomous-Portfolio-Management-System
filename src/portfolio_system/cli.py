import argparse
import json
from .engine import PortfolioSimulation
from .metrics import max_drawdown, return_statistics

def main() -> None:
    parser = argparse.ArgumentParser(description="Run deterministic multi-client portfolio simulation")
    parser.add_argument("--clients", type=int, default=50)
    parser.add_argument("--months", type=int, default=24)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()
    result = PortfolioSimulation(args.clients, args.months, args.seed).run()
    stats = return_statistics([result.initial_aum, *result.monthly_aum])
    output = {
        "seed": result.seed, "clients": result.clients, "months": result.months,
        "initial_aum": float(result.initial_aum), "final_aum": float(result.final_aum),
        "orders_submitted": result.orders_submitted, "orders_filled": result.orders_filled,
        "orders_rejected": result.orders_rejected, "compliance_blocks": result.compliance_blocks,
        "post_fill_rollbacks": result.post_fill_rollbacks,
        "final_state_structural_failures": result.final_state_structural_failures,
        "final_policy_limit_drift_accounts": result.final_policy_limit_drift_accounts,
        "gross_traded_notional": float(result.total_notional),
        "aggregate_max_drawdown": float(max_drawdown([result.initial_aum, *result.monthly_aum])),
        "worst_client_max_drawdown": float(result.max_drawdown), **stats,
        "runtime_seconds": result.runtime_seconds,
    }
    print(json.dumps(output, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
