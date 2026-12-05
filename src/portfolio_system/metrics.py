from decimal import Decimal
from math import sqrt

def max_drawdown(values: list[Decimal]) -> Decimal:
    peak = Decimal("0")
    worst = Decimal("0")
    for value in values:
        peak = max(peak, value)
        if peak > 0:
            worst = max(worst, (peak - value) / peak)
    return worst

def return_statistics(values: list[Decimal]) -> dict[str, float]:
    returns = [float(values[i] / values[i-1] - 1) for i in range(1, len(values)) if values[i-1] > 0]
    if len(returns) < 2:
        return {"annualized_volatility": 0.0, "sharpe_zero_rf": 0.0}
    mean = sum(returns) / len(returns)
    variance = sum((x - mean) ** 2 for x in returns) / (len(returns) - 1)
    vol = sqrt(variance) * sqrt(12)
    return {"annualized_volatility": vol, "sharpe_zero_rf": (mean * 12 / vol) if vol else 0.0}
