from decimal import Decimal
from .domain import Mandate

ASSETS = frozenset({"EQUITY_INDEX", "GOVERNMENT_BOND", "GOLD"})

def mandate_for(client_number: int) -> Mandate:
    """Assign a mandate deterministically from the client's risk cohort."""
    cohort = client_number % 3
    if cohort == 0:
        weights = {"EQUITY_INDEX": Decimal("0.25"), "GOVERNMENT_BOND": Decimal("0.45"), "GOLD": Decimal("0.15")}
        mandate = Mandate("capital_preservation", ASSETS, weights, Decimal("0.10"), Decimal("0.60"), Decimal("1.00"), Decimal("0.12"))
    elif cohort == 1:
        weights = {"EQUITY_INDEX": Decimal("0.45"), "GOVERNMENT_BOND": Decimal("0.30"), "GOLD": Decimal("0.15")}
        mandate = Mandate("balanced_growth", ASSETS, weights, Decimal("0.10"), Decimal("0.65"), Decimal("1.00"), Decimal("0.18"))
    else:
        weights = {"EQUITY_INDEX": Decimal("0.60"), "GOVERNMENT_BOND": Decimal("0.15"), "GOLD": Decimal("0.15")}
        mandate = Mandate("long_term_growth", ASSETS, weights, Decimal("0.10"), Decimal("0.65"), Decimal("1.00"), Decimal("0.25"))
    mandate.validate()
    return mandate
