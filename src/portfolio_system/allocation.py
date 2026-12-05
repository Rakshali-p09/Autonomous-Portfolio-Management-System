from decimal import Decimal, ROUND_DOWN, ROUND_UP
from .domain import Account, Order, ZERO


class RebalancePlanner:
    """Band-based rebalancer with explicit cash and concentration remediation."""

    def __init__(self, tolerance: Decimal = Decimal("0.025")):
        self.tolerance = tolerance

    def propose(self, account: Account, marks: dict[str, Decimal], month: int) -> list[Order]:
        nav = account.nav(marks)
        if nav <= ZERO:
            return []

        sell_quantities: dict[str, Decimal] = {}
        buy_intents: list[tuple[str, Decimal]] = []

        # Calculate ordinary target-weight rebalancing intents.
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
            if gap < ZERO:
                sell_quantities[asset] = quantity
            else:
                buy_intents.append((asset, quantity))

        # Hard concentration limits override the ordinary no-trade band.
        for asset in sorted(account.mandate.permitted_assets):
            price = marks[asset]
            current_value = account.positions.get(asset, ZERO) * price
            excess = current_value - nav * account.mandate.asset_ceiling
            if excess > ZERO:
                required = (excess / price).quantize(Decimal("0.000001"), rounding=ROUND_UP)
                sell_quantities[asset] = min(
                    account.positions.get(asset, ZERO),
                    max(sell_quantities.get(asset, ZERO), required),
                )

        # Restore the cash floor after accounting for all planned sells.
        cash_after_sells = account.cash + sum(
            (quantity * marks[asset] for asset, quantity in sell_quantities.items()), ZERO
        )
        reserve_shortfall = max(ZERO, nav * account.mandate.cash_floor - cash_after_sells)
        if reserve_shortfall > ZERO:
            # Sell the largest remaining holdings first; ties are deterministic.
            assets_by_value = sorted(
                account.mandate.permitted_assets,
                key=lambda asset: (
                    -(account.positions.get(asset, ZERO) - sell_quantities.get(asset, ZERO)) * marks[asset],
                    asset,
                ),
            )
            for asset in assets_by_value:
                price = marks[asset]
                available = max(
                    ZERO,
                    account.positions.get(asset, ZERO) - sell_quantities.get(asset, ZERO),
                )
                if available <= ZERO:
                    continue
                needed = (reserve_shortfall / price).quantize(
                    Decimal("0.000001"), rounding=ROUND_UP
                )
                extra = min(available, needed)
                if extra <= ZERO:
                    continue
                sell_quantities[asset] = sell_quantities.get(asset, ZERO) + extra
                reserve_shortfall = max(ZERO, reserve_shortfall - extra * price)
                if reserve_shortfall <= ZERO:
                    break

        sells = [
            Order(
                f"{account.client_id}:{month}:{asset}:SELL",
                account.client_id,
                asset,
                "SELL",
                quantity,
                marks[asset],
                month,
            )
            for asset, quantity in sorted(sell_quantities.items())
            if quantity > ZERO
        ]

        cash_after_sells = account.cash + sum(
            (order.quantity * order.limit_price for order in sells), ZERO
        )
        spendable = max(ZERO, cash_after_sells - nav * account.mandate.cash_floor)
        buys: list[Order] = []
        for asset, desired in buy_intents:
            price = marks[asset]
            affordable = (spendable / price).quantize(Decimal("0.000001"), rounding=ROUND_DOWN)
            quantity = min(desired, affordable)
            if quantity <= ZERO:
                continue
            buys.append(Order(
                f"{account.client_id}:{month}:{asset}:BUY",
                account.client_id,
                asset,
                "BUY",
                quantity,
                price,
                month,
            ))
            spendable -= quantity * price
        return sells + buys
