from decimal import Decimal
from .domain import Account, Decision, Order, ZERO


class RiskGate:
    def approve(self, account: Account, order: Order, marks: dict[str, Decimal], month_notional: Decimal) -> Decision:
        if order.client_id != account.client_id:
            return Decision(False, "CLIENT_MISMATCH")
        if order.asset not in account.mandate.permitted_assets or order.asset not in marks:
            return Decision(False, "ASSET_NOT_AUTHORIZED")
        if order.side not in {"BUY", "SELL"} or not order.quantity.is_finite() or order.quantity <= ZERO:
            return Decision(False, "INVALID_ORDER")
        price = marks[order.asset]
        if not price.is_finite() or price <= ZERO or order.limit_price != price:
            return Decision(False, "INVALID_OR_STALE_MARK")
        if order.order_id in account.executed_ids:
            return Decision(False, "DUPLICATE_ORDER")
        nav = account.nav(marks)
        notional = order.quantity * price
        if (month_notional + notional) / nav > account.mandate.monthly_turnover_limit:
            return Decision(False, "TURNOVER_LIMIT")
        if order.side == "SELL":
            if account.positions.get(order.asset, ZERO) < order.quantity:
                return Decision(False, "INSUFFICIENT_UNITS")
        else:
            projected_cash = account.cash - notional
            if projected_cash < nav * account.mandate.cash_floor:
                return Decision(False, "CASH_RESERVE")
            projected_weight = (account.positions.get(order.asset, ZERO) * price + notional) / nav
            if projected_weight > account.mandate.asset_ceiling:
                return Decision(False, "CONCENTRATION_LIMIT")
            if account.peak_nav > ZERO and (account.peak_nav - nav) / account.peak_nav > account.mandate.drawdown_buy_halt:
                return Decision(False, "DRAWDOWN_BUY_HALT")
        return Decision(True, "APPROVED")


class ComplianceGate:
    """Independent mandate and suitability check."""

    def inspect(self, account: Account, order: Order, marks: dict[str, Decimal]) -> Decision:
        if order.client_id != account.client_id:
            return Decision(False, "MANDATE_OWNER_MISMATCH")
        if order.asset not in account.mandate.permitted_assets:
            return Decision(False, "PROHIBITED_INSTRUMENT")
        if order.asset not in marks or marks[order.asset] <= ZERO:
            return Decision(False, "UNPRICEABLE_INSTRUMENT")
        if order.quantity <= ZERO or not order.quantity.is_finite():
            return Decision(False, "NON_POSITIVE_OR_NONFINITE_SIZE")
        if order.limit_price != marks[order.asset]:
            return Decision(False, "PRICE_NOT_CURRENT")
        if order.side == "BUY":
            nav = account.nav(marks)
            post_weight = (account.positions.get(order.asset, ZERO) * marks[order.asset] + order.quantity * marks[order.asset]) / nav
            if post_weight > account.mandate.asset_ceiling:
                return Decision(False, "UNSUITABLE_CONCENTRATION")
        elif order.side == "SELL":
            if account.positions.get(order.asset, ZERO) < order.quantity:
                return Decision(False, "SELL_EXCEEDS_POSITION")
        else:
            return Decision(False, "UNKNOWN_SIDE")
        return Decision(True, "COMPLIANT")


class StateAuditor:
    def audit_structure(self, account: Account, marks: dict[str, Decimal]) -> Decision:
        """Check ledger/market integrity independently of market-driven policy drift."""
        if not account.cash.is_finite() or account.cash < ZERO:
            return Decision(False, "INVALID_CASH_LEDGER")
        if set(account.positions) - account.mandate.permitted_assets:
            return Decision(False, "UNAUTHORIZED_POSITION")
        if any(not q.is_finite() or q < ZERO for q in account.positions.values()):
            return Decision(False, "INVALID_POSITION")
        if set(account.mandate.permitted_assets) - set(marks):
            return Decision(False, "INCOMPLETE_MARKET_SNAPSHOT")
        if any(not marks[a].is_finite() or marks[a] <= ZERO for a in account.mandate.permitted_assets):
            return Decision(False, "INVALID_MARKET_MARK")
        nav = account.nav(marks)
        if not nav.is_finite() or nav <= ZERO:
            return Decision(False, "INVALID_NAV")
        return Decision(True, "STRUCTURE_VALID")

    def _policy_violations(self, account: Account, marks: dict[str, Decimal]) -> tuple[Decimal, Decimal]:
        nav = account.nav(marks)
        cash_deficit = max(ZERO, account.mandate.cash_floor - account.cash / nav)
        concentration_excess = max(
            (max(ZERO, weight - account.mandate.asset_ceiling) for weight in account.weights(marks).values()),
            default=ZERO,
        )
        return cash_deficit, concentration_excess

    def audit(self, account: Account, marks: dict[str, Decimal]) -> Decision:
        structural = self.audit_structure(account, marks)
        if not structural.approved:
            return structural
        cash_deficit, concentration_excess = self._policy_violations(account, marks)
        tolerance = Decimal("0.000001")
        if cash_deficit > tolerance:
            return Decision(False, "POST_FILL_CASH_FLOOR")
        if concentration_excess > tolerance:
            return Decision(False, "POST_FILL_CONCENTRATION")
        return Decision(True, "STATE_VALID")

    def audit_transition(self, before: Account, after: Account, marks: dict[str, Decimal]) -> Decision:
        """Permit intermediate risk-reducing fills while a drift remediation is in progress."""
        structural = self.audit_structure(after, marks)
        if not structural.approved:
            return structural
        before_cash, before_concentration = self._policy_violations(before, marks)
        after_cash, after_concentration = self._policy_violations(after, marks)
        tolerance = Decimal("0.000001")
        if after_cash > before_cash + tolerance or after_concentration > before_concentration + tolerance:
            return Decision(False, "POLICY_BREACH_WORSENED")
        if after_cash <= tolerance and after_concentration <= tolerance:
            return Decision(True, "STATE_VALID")
        return Decision(True, "RISK_REDUCING_TRANSITION")
