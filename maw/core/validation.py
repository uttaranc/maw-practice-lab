"""Input validation shared by every module (a supporting technical control)."""
from decimal import Decimal, InvalidOperation


def to_amount(value):
    """Return value as an exact, finite, non-negative Decimal, or None if it is unusable."""
    if value is None or isinstance(value, bool):
        return None
    try:
        amount = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return None
    if not amount.is_finite() or amount < 0:
        return None
    return amount
