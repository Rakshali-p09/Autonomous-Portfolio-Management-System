from decimal import Decimal
from .domain import Account, Order, ZERO

class ExecutionLedger:
    """Atomic fill application with idempotency and explicit cash/units conservation."""
    def apply(self, account: Account, order: Order, price: Decimal) -> None:
        if order.order_id in account.executed_ids:
            raise ValueError("Duplicate order identifier")
        notional = order.quantity * price
        if order.side == "BUY":
            if account.cash < notional:
                raise ValueError("Insufficient cash")
            account.cash -= notional
            account.positions[order.asset] = account.positions.get(order.asset, ZERO) + order.quantity
        elif order.side == "SELL":
            held = account.positions.get(order.asset, ZERO)
            if held < order.quantity:
                raise ValueError("Insufficient units")
            account.positions[order.asset] = held - order.quantity
            account.cash += notional
        else:
            raise ValueError("Unsupported order side")
        account.executed_ids.add(order.order_id)
