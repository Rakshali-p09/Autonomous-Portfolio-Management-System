from decimal import Decimal, ROUND_DOWN
from .domain import Account, Order, ZERO

class RebalancePlanner:
    """Band-based target-weight rebalancer; sells are proposed before buys."""
    def __init__(self, tolerance: Decimal = Decimal("0.025")):
        self.tolerance = tolerance

    def propose(self, account: Account, marks: dict[str, Decimal], month: int) -> list[Order]:
        nav = account.nav(marks)
        if nav <= ZERO:
            return []
        sells: list[Order] = []
        buy_intents: list[tuple[str, Decimal]] = []
        for asset in sorted(account.mandate.permitted_assets):
            price = marks[asset]
            current_value = account.positions.get(asset, ZERO) * price
            target_value = nav * account.mandate.target_weights.get(asset, ZERO)
            gap = target_value - current_value
            if abs(gap) <= nav * self.tolerance:
                continue
            quantity = (abs(gap) / price).quantize(Decimal("0.000001"), rounding=ROUND_DOWN)
            if quantity <= ZERO:
                continue
            side = "BUY" if gap > ZERO else "SELL"
            if side == "SELL":
                sells.append(Order(f"{account.client_id}:{month}:{asset}:{side}", account.client_id, asset, side, quantity, price, month))
            else:
                buy_intents.append((asset, quantity))
        cash_after_sells = account.cash + sum((o.quantity * o.limit_price for o in sells), ZERO)
        spendable = max(ZERO, cash_after_sells - nav * account.mandate.cash_floor)
        buys: list[Order] = []
        for asset, desired in buy_intents:
            price = marks[asset]
            affordable = (spendable / price).quantize(Decimal("0.000001"), rounding=ROUND_DOWN)
            quantity = min(desired, affordable)
            if quantity <= ZERO:
                continue
            buys.append(Order(f"{account.client_id}:{month}:{asset}:BUY", account.client_id, asset, "BUY", quantity, price, month))
            spendable -= quantity * price
        return sells + buys
